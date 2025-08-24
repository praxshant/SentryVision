import cv2
import os
import json
import smtplib
import logging
from datetime import datetime, timedelta
from email.mime.text import MIMEText
from email.mime.image import MIMEImage
from email.mime.multipart import MIMEMultipart
import config
from typing import Dict, List, Optional, Tuple
import numpy as np

# Configure logging
logging.basicConfig(level=getattr(logging, config.LOG_LEVEL))
logger = logging.getLogger(__name__)

class AlertSystem:
    def __init__(self):
        """Initialize the alert system with configuration"""
        self.event_count = 0
        self.alert_history = []
        self.last_alert_time = None
        self.alert_cooldown = 30  # seconds between alerts
        
        # Ensure directories exist
        if config.ALERT_SNAPSHOT_SAVE:
            os.makedirs(config.ALERT_SNAPSHOT_DIR, exist_ok=True)
        
        # Initialize email settings
        self.email_enabled = config.ALERT_EMAIL_ENABLED
        self.smtp_server = config.ALERT_EMAIL_SMTP_SERVER
        self.smtp_port = config.ALERT_EMAIL_PORT
        self.email_username = config.ALERT_EMAIL_USERNAME
        self.email_password = config.ALERT_EMAIL_PASSWORD
        
        # Initialize sound settings
        self.sound_enabled = config.ALERT_SOUND_ENABLED
        
        logger.info("Alert system initialized successfully")

    def alert(self, frame: np.ndarray, bbox: Tuple[int, int, int, int], 
              speed: float, classification: str = 'thrown', 
              confidence: float = 1.0, trajectory: Optional[List[Tuple[int, int]]] = None) -> Dict:
        """Generate an alert for detected object"""
        try:
            # Check cooldown to prevent spam
            if self.last_alert_time and (datetime.now() - self.last_alert_time).seconds < self.alert_cooldown:
                logger.debug("Alert suppressed due to cooldown")
                return {}
            
            self.event_count += 1
            timestamp = datetime.now()
            self.last_alert_time = timestamp
            
            # Create alert data
            alert_data = {
                'event_id': self.event_count,
                'timestamp': timestamp.isoformat(),
                'bbox': bbox,
                'speed': speed,
                'classification': classification,
                'confidence': confidence,
                'trajectory': trajectory or []
            }
            
            # Draw alert overlay on frame
            annotated_frame = self._draw_alert_overlay(frame, bbox, speed, classification)
            
            # Save snapshot
            snapshot_path = None
            if config.ALERT_SNAPSHOT_SAVE:
                snapshot_path = self._save_snapshot(annotated_frame, alert_data)
                alert_data['snapshot_path'] = snapshot_path
            
            # Console logging
            self._log_alert(alert_data)
            
            # Email alert
            if self.email_enabled and self.email_username and self.email_password:
                self._send_email_alert(alert_data, snapshot_path)
            
            # Sound alert
            if self.sound_enabled:
                self._play_sound_alert()
            
            # Store in history
            self.alert_history.append(alert_data)
            
            # Keep only recent alerts in memory
            if len(self.alert_history) > 100:
                self.alert_history = self.alert_history[-100:]
            
            logger.info(f"Alert generated: Event {self.event_count} - {classification} object detected")
            return alert_data
            
        except Exception as e:
            logger.error(f"Error generating alert: {e}")
            return {}

    def _draw_alert_overlay(self, frame: np.ndarray, bbox: Tuple[int, int, int, int], 
                           speed: float, classification: str) -> np.ndarray:
        """Draw alert information overlay on the frame"""
        try:
            annotated_frame = frame.copy()
            x, y, w, h = bbox
            
            # Draw bounding box
            color = (0, 0, 255) if classification == 'thrown' else (0, 255, 255)
            cv2.rectangle(annotated_frame, (x, y), (x + w, y + h), color, 3)
            
            # Draw alert text
            cv2.putText(annotated_frame, f'ALERT! {classification.upper()}', 
                       (x, y - 20), cv2.FONT_HERSHEY_SIMPLEX, 0.8, color, 2)
            cv2.putText(annotated_frame, f'Speed: {speed:.1f} px/frame', 
                       (x, y - 5), cv2.FONT_HERSHEY_SIMPLEX, 0.6, color, 2)
            
            # Draw timestamp
            timestamp_str = datetime.now().strftime('%Y-%m-%d %H:%M:%S')
            cv2.putText(annotated_frame, timestamp_str, (10, 30), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            # Draw event counter
            cv2.putText(annotated_frame, f'Events: {self.event_count}', (10, 60), 
                       cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 255, 255), 2)
            
            return annotated_frame
            
        except Exception as e:
            logger.error(f"Error drawing alert overlay: {e}")
            return frame

    def _save_snapshot(self, frame: np.ndarray, alert_data: Dict) -> Optional[str]:
        """Save alert snapshot to disk"""
        try:
            timestamp = datetime.fromisoformat(alert_data['timestamp'])
            filename = f"event_{alert_data['event_id']}_{timestamp.strftime('%Y%m%d_%H%M%S')}.jpg"
            filepath = os.path.join(config.ALERT_SNAPSHOT_DIR, filename)
            
            # Save with specified quality
            cv2.imwrite(filepath, frame, [cv2.IMWRITE_JPEG_QUALITY, config.VIDEO_QUALITY])
            
            logger.debug(f"Snapshot saved: {filepath}")
            return filepath
            
        except Exception as e:
            logger.error(f"Error saving snapshot: {e}")
            return None

    def _log_alert(self, alert_data: Dict):
        """Log alert to console and file"""
        try:
            timestamp = datetime.fromisoformat(alert_data['timestamp'])
            log_message = (
                f"[{timestamp.strftime('%Y-%m-%d %H:%M:%S')}] "
                f"ALERT: {alert_data['classification']} object detected - "
                f"Event {alert_data['event_id']}, "
                f"Speed: {alert_data['speed']:.1f} px/frame, "
                f"Confidence: {alert_data['confidence']:.2f}, "
                f"BBox: {alert_data['bbox']}"
            )
            
            print(log_message)
            logger.info(log_message)
            
        except Exception as e:
            logger.error(f"Error logging alert: {e}")

    def _send_email_alert(self, alert_data: Dict, snapshot_path: Optional[str]):
        """Send email alert with snapshot attachment"""
        try:
            if not all([self.smtp_server, self.email_username, self.email_password]):
                logger.warning("Email alert not configured properly")
                return
            
            # Create message
            msg = MIMEMultipart()
            msg['From'] = self.email_username
            msg['To'] = self.email_username  # Send to self for now
            msg['Subject'] = f"SentryVision Alert - {alert_data['classification']} Object Detected"
            
            # Email body
            body = f"""
            SentryVision has detected a {alert_data['classification']} object!
            
            Event Details:
            - Event ID: {alert_data['event_id']}
            - Timestamp: {alert_data['timestamp']}
            - Speed: {alert_data['speed']:.1f} px/frame
            - Confidence: {alert_data['confidence']:.2f}
            - Bounding Box: {alert_data['bbox']}
            
            This is an automated alert from your SentryVision surveillance system.
            """
            
            msg.attach(MIMEText(body, 'plain'))
            
            # Attach snapshot if available
            if snapshot_path and os.path.exists(snapshot_path):
                with open(snapshot_path, 'rb') as f:
                    img = MIMEImage(f.read())
                    img.add_header('Content-Disposition', 'attachment', 
                                 filename=os.path.basename(snapshot_path))
                    msg.attach(img)
            
            # Send email
            with smtplib.SMTP(self.smtp_server, self.smtp_port) as server:
                server.starttls()
                server.login(self.email_username, self.email_password)
                server.send_message(msg)
            
            logger.info(f"Email alert sent for event {alert_data['event_id']}")
            
        except Exception as e:
            logger.error(f"Error sending email alert: {e}")

    def _play_sound_alert(self):
        """Play sound alert (platform-dependent)"""
        try:
            import platform
            system = platform.system()
            
            if system == "Windows":
                import winsound
                winsound.MessageBeep(winsound.MB_ICONEXCLAMATION)
            elif system == "Darwin":  # macOS
                os.system("afplay /System/Library/Sounds/Glass.aiff")
            elif system == "Linux":
                os.system("paplay /usr/share/sounds/freedesktop/stereo/complete.oga")
            else:
                # Fallback: print bell character
                print('\a')
                
            logger.debug("Sound alert played")
            
        except Exception as e:
            logger.error(f"Error playing sound alert: {e}")

    def overlay_event_log(self, frame: np.ndarray) -> np.ndarray:
        """Overlay event information on the frame"""
        try:
            annotated_frame = frame.copy()
            
            # Draw event counter
            cv2.putText(annotated_frame, f'Events: {self.event_count}', 
                       (10, 30), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 255), 2)
            
            # Draw last alert time if available
            if self.last_alert_time:
                time_since = (datetime.now() - self.last_alert_time).seconds
                cv2.putText(annotated_frame, f'Last Alert: {time_since}s ago', 
                           (10, 60), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 255, 255), 2)
            
            # Draw system status
            status = "ACTIVE" if self.event_count > 0 else "WAITING"
            color = (0, 255, 0) if status == "ACTIVE" else (0, 255, 255)
            cv2.putText(annotated_frame, f'Status: {status}', 
                       (10, 90), cv2.FONT_HERSHEY_SIMPLEX, 0.7, color, 2)
            
            return annotated_frame
            
        except Exception as e:
            logger.error(f"Error overlaying event log: {e}")
            return frame

    def get_alert_history(self, limit: int = 50) -> List[Dict]:
        """Get recent alert history"""
        try:
            return self.alert_history[-limit:] if self.alert_history else []
        except Exception as e:
            logger.error(f"Error getting alert history: {e}")
            return []

    def get_alert_statistics(self) -> Dict:
        """Get alert system statistics"""
        try:
            total_alerts = len(self.alert_history)
            today = datetime.now().date()
            today_alerts = sum(1 for alert in self.alert_history 
                             if datetime.fromisoformat(alert['timestamp']).date() == today)
            
            # Classification breakdown
            classifications = {}
            for alert in self.alert_history:
                cls = alert.get('classification', 'unknown')
                classifications[cls] = classifications.get(cls, 0) + 1
            
            return {
                'total_alerts': total_alerts,
                'today_alerts': today_alerts,
                'classifications': classifications,
                'last_alert_time': self.last_alert_time.isoformat() if self.last_alert_time else None,
                'system_uptime': self._get_system_uptime()
            }
            
        except Exception as e:
            logger.error(f"Error getting alert statistics: {e}")
            return {}

    def _get_system_uptime(self) -> str:
        """Get system uptime string"""
        try:
            if not self.last_alert_time:
                return "Unknown"
            
            uptime = datetime.now() - self.last_alert_time
            hours = int(uptime.total_seconds() // 3600)
            minutes = int((uptime.total_seconds() % 3600) // 60)
            seconds = int(uptime.total_seconds() % 60)
            
            return f"{hours:02d}:{minutes:02d}:{seconds:02d}"
            
        except Exception as e:
            logger.error(f"Error calculating uptime: {e}")
            return "Unknown"

    def clear_history(self):
        """Clear alert history"""
        try:
            self.alert_history.clear()
            logger.info("Alert history cleared")
        except Exception as e:
            logger.error(f"Error clearing alert history: {e}")

    def export_alerts(self, filepath: str, format: str = 'json'):
        """Export alerts to file"""
        try:
            if format.lower() == 'json':
                with open(filepath, 'w') as f:
                    json.dump(self.alert_history, f, indent=2, default=str)
            elif format.lower() == 'csv':
                import csv
                with open(filepath, 'w', newline='') as f:
                    if self.alert_history:
                        writer = csv.DictWriter(f, fieldnames=self.alert_history[0].keys())
                        writer.writeheader()
                        writer.writerows(self.alert_history)
            else:
                raise ValueError(f"Unsupported format: {format}")
            
            logger.info(f"Alerts exported to {filepath}")
            
        except Exception as e:
            logger.error(f"Error exporting alerts: {e}")

    def configure_email(self, smtp_server: str, smtp_port: int, 
                       username: str, password: str):
        """Configure email settings"""
        try:
            self.smtp_server = smtp_server
            self.smtp_port = smtp_port
            self.email_username = username
            self.email_password = password
            self.email_enabled = True
            
            logger.info("Email configuration updated")
            
        except Exception as e:
            logger.error(f"Error configuring email: {e}")

    def set_alert_cooldown(self, seconds: int):
        """Set alert cooldown period"""
        try:
            self.alert_cooldown = max(1, seconds)
            logger.info(f"Alert cooldown set to {self.alert_cooldown} seconds")
        except Exception as e:
            logger.error(f"Error setting alert cooldown: {e}") 