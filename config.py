# Configuration parameters for SentryVision - Critical Region Object Throw Detection System

# System Information
PROJECT_NAME = "SentryVision"
VERSION = "2.0.0"
DEBUG_MODE = False  # Set to False for production

# Motion detection thresholds
MOTION_DETECTION_THRESHOLD = 25
TEMPORAL_CONSISTENCY_FRAMES = 4  # Number of frames for temporal check

# Object size limits (in pixels)
MIN_OBJECT_AREA = 100
MAX_OBJECT_AREA = 2500

# Speed thresholds (in pixels/frame)
MIN_SPEED_THRESHOLD = 50

# Morphological operation kernel sizes
MORPH_KERNEL_SIZE = (5, 5)

# Alert settings
ALERT_SNAPSHOT_SAVE = True
ALERT_SNAPSHOT_DIR = 'snapshots'
ALERT_SOUND_ENABLED = True
ALERT_EMAIL_ENABLED = False
ALERT_EMAIL_SMTP_SERVER = 'smtp.gmail.com'
ALERT_EMAIL_PORT = 587
ALERT_EMAIL_USERNAME = ''
ALERT_EMAIL_PASSWORD = ''

# ROI settings
ROI_SAVE_PATH = 'roi_coords.npy'
ROI_AUTO_SAVE = True

# Video settings
TARGET_FPS = 20
VIDEO_QUALITY = 85  # JPEG quality for snapshots
VIDEO_BUFFER_SIZE = 100  # Number of frames to buffer

# Video source settings
DEFAULT_SOURCE_TYPE = "webcam"
RTSP_CONNECTION_TIMEOUT = 10
RTSP_RECONNECT_ATTEMPTS = 3
RTSP_RECONNECT_DELAY = 5
VIDEO_FILE_LOOP = True
SUPPORTED_VIDEO_FORMATS = ['.mp4', '.avi', '.mov', '.mkv', '.flv']
UPLOADED_VIDEOS_DIR = 'uploaded_videos'
RECORDED_STREAMS_DIR = 'recorded_streams'

# Database settings
DATABASE_PATH = 'events.db'
DATABASE_BACKUP_ENABLED = True
DATABASE_BACKUP_INTERVAL = 24  # hours
DATABASE_MAX_EVENTS = 10000  # Maximum events to keep

# Web interface settings
WEB_HOST = '0.0.0.0'
WEB_PORT = 5000
WEB_SECRET_KEY = 'sentryvision_production_key_change_in_production'
WEB_MAX_UPLOAD_SIZE = 500 * 1024 * 1024  # 500MB
WEB_SESSION_TIMEOUT = 3600  # 1 hour

# Performance settings
THREAD_POOL_SIZE = 4
FRAME_PROCESSING_TIMEOUT = 5.0  # seconds
MEMORY_LIMIT_MB = 1024  # Maximum memory usage

# Logging settings
LOG_LEVEL = 'INFO'  # DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_FILE = 'sentryvision.log'
LOG_MAX_SIZE = 10 * 1024 * 1024  # 10MB
LOG_BACKUP_COUNT = 5

# Security settings
RATE_LIMIT_ENABLED = True
RATE_LIMIT_REQUESTS = 100  # requests per minute
RATE_LIMIT_WINDOW = 60  # seconds
CORS_ENABLED = False  # Enable for cross-origin requests

# Production deployment
PRODUCTION_MODE = False
NGINX_PROXY_HEADERS = True
GUNICORN_WORKERS = 4
GUNICORN_WORKER_CLASS = 'eventlet'
GUNICORN_BIND = '0.0.0.0:5000'
GUNICORN_TIMEOUT = 120
GUNICORN_KEEPALIVE = 2 