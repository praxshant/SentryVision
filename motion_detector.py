import cv2
import numpy as np
import config
from collections import deque
import logging
import time
from typing import List, Dict, Tuple, Optional

# Configure logging
logging.basicConfig(level=getattr(logging, config.LOG_LEVEL))
logger = logging.getLogger(__name__)

class TrackedObject:
    def __init__(self, object_id: int, centroid: Tuple[int, int], bbox: Tuple[int, int, int, int]):
        self.id = object_id
        self.centroids = deque([centroid], maxlen=30)
        self.bboxes = deque([bbox], maxlen=30)
        self.kalman = cv2.KalmanFilter(4, 2)
        self.kalman.measurementMatrix = np.eye(2, 4, dtype=np.float32)
        self.kalman.transitionMatrix = np.array([[1,0,1,0],[0,1,0,1],[0,0,1,0],[0,0,0,1]], np.float32)
        self.kalman.processNoiseCov = np.eye(4, dtype=np.float32) * 0.03
        self.kalman.statePre = np.array([[centroid[0]], [centroid[1]], [0], [0]], dtype=np.float32)
        self.kalman.statePost = np.array([[centroid[0]], [centroid[1]], [0], [0]], dtype=np.float32)
        self.last_seen = 0
        self.direction = None
        self.trajectory = []
        self.classification = None
        self.confidence = 1.0
        self.creation_time = time.time()

    def update(self, centroid: Tuple[int, int], bbox: Tuple[int, int, int, int], confidence: float = 1.0):
        """Update object tracking with new detection"""
        try:
            self.centroids.append(centroid)
            self.bboxes.append(bbox)
            self.confidence = confidence
            
            # Update Kalman filter
            measurement = np.array([[np.float32(centroid[0])], [np.float32(centroid[1])]])
            self.kalman.correct(measurement)
            
            self.last_seen = 0
            self.trajectory.append(centroid)
            
            # Calculate direction if we have enough points
            if len(self.centroids) > 1:
                dx = self.centroids[-1][0] - self.centroids[0][0]
                dy = self.centroids[-1][1] - self.centroids[0][1]
                self.direction = np.arctan2(dy, dx)
                
        except Exception as e:
            logger.error(f"Error updating tracked object {self.id}: {e}")

    def predict(self) -> Tuple[int, int]:
        """Predict next position using Kalman filter"""
        try:
            pred = self.kalman.predict()
            return int(pred[0]), int(pred[1])
        except Exception as e:
            logger.error(f"Error predicting position for object {self.id}: {e}")
            # Return last known position as fallback
            return self.centroids[-1] if self.centroids else (0, 0)

    def get_speed(self) -> float:
        """Calculate object speed in pixels per frame"""
        try:
            if len(self.centroids) < 2:
                return 0.0
            return np.linalg.norm(np.array(self.centroids[-1]) - np.array(self.centroids[-2]))
        except Exception as e:
            logger.error(f"Error calculating speed for object {self.id}: {e}")
            return 0.0

    def get_direction(self) -> Optional[float]:
        """Get object direction in radians"""
        return self.direction

    def get_trajectory(self) -> List[Tuple[int, int]]:
        """Get object trajectory"""
        return list(self.trajectory)

    def get_age(self) -> float:
        """Get object age in seconds"""
        return time.time() - self.creation_time

    def classify_motion(self) -> str:
        """Classify motion type based on speed and trajectory"""
        try:
            speed = self.get_speed()
            age = self.get_age()
            
            # High speed and recent detection suggests thrown object
            if speed > config.MIN_SPEED_THRESHOLD and age < 5.0:
                return 'thrown'
            # Low speed or old detection suggests natural motion
            elif speed < config.MIN_SPEED_THRESHOLD * 0.5:
                return 'natural'
            # Medium speed could be either
            else:
                return 'suspicious'
                
        except Exception as e:
            logger.error(f"Error classifying motion for object {self.id}: {e}")
            return 'unknown'

    def is_valid(self) -> bool:
        """Check if object is still valid for tracking"""
        return self.last_seen < config.MAX_LOST_FRAMES and self.confidence > 0.1

class MotionDetector:
    def __init__(self):
        """Initialize motion detector with optimized parameters"""
        try:
            # Create background subtractor with optimized parameters
            self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
                history=100, 
                varThreshold=16,
                detectShadows=True
            )
            
            self.objects: Dict[int, TrackedObject] = {}
            self.next_id = 1
            self.max_lost = getattr(config, 'MAX_LOST_FRAMES', 10)
            self.frame_count = 0
            self.adaptive_lr = 0.01
            
            # Performance tracking
            self.processing_times = deque(maxlen=100)
            self.detection_count = 0
            
            # Initialize with error handling
            logger.info("Motion detector initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize motion detector: {e}")
            raise

    def background_subtraction(self, frame: np.ndarray, roi_mask: Optional[np.ndarray] = None) -> np.ndarray:
        """Perform background subtraction with ROI masking"""
        try:
            start_time = time.time()
            
            # Apply background subtraction
            fg_mask = self.bg_subtractor.apply(frame, learningRate=self.adaptive_lr)
            
            # Apply ROI mask if provided
            if roi_mask is not None:
                fg_mask = cv2.bitwise_and(fg_mask, fg_mask, mask=roi_mask)
            
            # Performance tracking
            processing_time = time.time() - start_time
            self.processing_times.append(processing_time)
            
            self.frame_count += 1
            
            # Log performance every 100 frames
            if self.frame_count % 100 == 0:
                avg_time = np.mean(self.processing_times)
                logger.debug(f"Average processing time: {avg_time:.4f}s")
            
            return fg_mask
            
        except Exception as e:
            logger.error(f"Error in background subtraction: {e}")
            # Return empty mask as fallback
            return np.zeros(frame.shape[:2], dtype=np.uint8)

    def filter_noise(self, fg_mask: np.ndarray, morph_kernel_size: Optional[int] = None) -> np.ndarray:
        """Apply morphological operations to reduce noise"""
        try:
            # Use provided morph_kernel_size if available, otherwise use config value
            if morph_kernel_size is None:
                kernel_size = config.MORPH_KERNEL_SIZE
            else:
                kernel_size = (morph_kernel_size, morph_kernel_size)
            
            # Create morphological kernel
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, kernel_size)
            
            # Apply morphological operations
            opened = cv2.morphologyEx(fg_mask, cv2.MORPH_OPEN, kernel)
            closed = cv2.morphologyEx(opened, cv2.MORPH_CLOSE, kernel)
            
            return closed
            
        except Exception as e:
            logger.error(f"Error in noise filtering: {e}")
            return fg_mask

    def detect_contours(self, mask: np.ndarray) -> List[np.ndarray]:
        """Detect contours in the foreground mask"""
        try:
            contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
            return contours
        except Exception as e:
            logger.error(f"Error detecting contours: {e}")
            return []

    def update_tracks(self, detections: List[Tuple[Tuple[int, int], Tuple[int, int, int, int], float]]) -> List[Dict]:
        """Update object tracking with new detections"""
        try:
            events = []
            
            # Update existing tracks
            for obj_id, obj in list(self.objects.items()):
                obj.last_seen += 1
                
                # Remove old objects
                if not obj.is_valid():
                    del self.objects[obj_id]
                    continue
                
                # Predict next position
                predicted_pos = obj.predict()
                
                # Find best match for this object
                best_match = None
                best_distance = float('inf')
                
                for detection in detections:
                    centroid, bbox, confidence = detection
                    distance = np.linalg.norm(np.array(centroid) - np.array(predicted_pos))
                    
                    if distance < best_distance and distance < 100:  # Max distance threshold
                        best_distance = distance
                        best_match = detection
                
                if best_match:
                    centroid, bbox, confidence = best_match
                    obj.update(centroid, bbox, confidence)
                    
                    # Check if this is a new event
                    if obj.classify_motion() == 'thrown':
                        events.append({
                            'object_id': obj_id,
                            'timestamp': time.time(),
                            'speed': obj.get_speed(),
                            'direction': obj.get_direction(),
                            'classification': obj.classify_motion(),
                            'bbox': bbox,
                            'trajectory': obj.get_trajectory(),
                            'confidence': obj.confidence
                        })
                        self.detection_count += 1
                
                # Remove matched detection
                if best_match in detections:
                    detections.remove(best_match)
            
            # Create new tracks for unmatched detections
            for detection in detections:
                centroid, bbox, confidence = detection
                
                # Filter by size
                area = bbox[2] * bbox[3]
                if config.MIN_OBJECT_AREA <= area <= config.MAX_OBJECT_AREA:
                    new_obj = TrackedObject(self.next_id, centroid, bbox)
                    new_obj.confidence = confidence
                    self.objects[self.next_id] = new_obj
                    self.next_id += 1
            
            return events
            
        except Exception as e:
            logger.error(f"Error updating tracks: {e}")
            return []

    def process_frame(self, frame: np.ndarray, roi_mask: Optional[np.ndarray] = None, 
                     morph_kernel_size: Optional[int] = None) -> Tuple[np.ndarray, List[Dict]]:
        """Process a single frame and return processed frame with events"""
        try:
            # Background subtraction
            fg_mask = self.background_subtraction(frame, roi_mask)
            
            # Noise filtering
            filtered_mask = self.filter_noise(fg_mask, morph_kernel_size)
            
            # Contour detection
            contours = self.detect_contours(filtered_mask)
            
            # Extract detection data
            detections = []
            for contour in contours:
                try:
                    # Calculate bounding box
                    x, y, w, h = cv2.boundingRect(contour)
                    area = w * h
                    
                    # Filter by size
                    if config.MIN_OBJECT_AREA <= area <= config.MAX_OBJECT_AREA:
                        centroid = (x + w // 2, y + h // 2)
                        bbox = (x, y, w, h)
                        
                        # Calculate confidence based on contour area and shape
                        contour_area = cv2.contourArea(contour)
                        confidence = min(1.0, contour_area / area)
                        
                        detections.append((centroid, bbox, confidence))
                        
                except Exception as e:
                    logger.warning(f"Error processing contour: {e}")
                    continue
            
            # Update tracking
            events = self.update_tracks(detections)
            
            # Draw results on frame
            processed_frame = self.draw_results(frame, filtered_mask, events)
            
            return processed_frame, events
            
        except Exception as e:
            logger.error(f"Error processing frame: {e}")
            return frame, []

    def draw_results(self, frame: np.ndarray, mask: np.ndarray, events: List[Dict]) -> np.ndarray:
        """Draw detection results on the frame"""
        try:
            result_frame = frame.copy()
            
            # Draw foreground mask overlay (semi-transparent)
            mask_colored = cv2.cvtColor(mask, cv2.COLOR_GRAY2BGR)
            cv2.addWeighted(result_frame, 0.7, mask_colored, 0.3, 0, result_frame)
            
            # Draw tracked objects
            for obj_id, obj in self.objects.items():
                if obj.centroids:
                    # Draw trajectory
                    if len(obj.centroids) > 1:
                        points = np.array(obj.centroids, dtype=np.int32)
                        cv2.polylines(result_frame, [points], False, (0, 255, 0), 2)
                    
                    # Draw bounding box
                    if obj.bboxes:
                        x, y, w, h = obj.bboxes[-1]
                        color = (0, 255, 0) if obj.classify_motion() == 'thrown' else (0, 255, 255)
                        cv2.rectangle(result_frame, (x, y), (x + w, y + h), color, 2)
                        
                        # Draw object ID and speed
                        speed = obj.get_speed()
                        cv2.putText(result_frame, f'ID:{obj_id} S:{speed:.1f}', 
                                  (x, y - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            # Draw events
            for event in events:
                x, y, w, h = event['bbox']
                cv2.rectangle(result_frame, (x, y), (x + w, y + h), (0, 0, 255), 3)
                cv2.putText(result_frame, 'ALERT!', (x, y - 10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 0, 255), 2)
            
            return result_frame
            
        except Exception as e:
            logger.error(f"Error drawing results: {e}")
            return frame

    def get_statistics(self) -> Dict:
        """Get detection statistics"""
        try:
            return {
                'total_objects': len(self.objects),
                'total_detections': self.detection_count,
                'frame_count': self.frame_count,
                'avg_processing_time': np.mean(self.processing_times) if self.processing_times else 0,
                'active_tracks': sum(1 for obj in self.objects.values() if obj.is_valid())
            }
        except Exception as e:
            logger.error(f"Error getting statistics: {e}")
            return {}

    def reset(self):
        """Reset the motion detector"""
        try:
            self.objects.clear()
            self.next_id = 1
            self.frame_count = 0
            self.detection_count = 0
            self.processing_times.clear()
            self.bg_subtractor = cv2.createBackgroundSubtractorMOG2(
                history=100, 
                varThreshold=16,
                detectShadows=True
            )
            logger.info("Motion detector reset successfully")
        except Exception as e:
            logger.error(f"Error resetting motion detector: {e}")