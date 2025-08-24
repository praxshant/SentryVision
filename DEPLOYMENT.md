# SentryVision Deployment Guide

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Run the Application

**Web Dashboard (Recommended):**
```bash
python app.py
```
- Open browser to: `http://localhost:4000`

**Desktop GUI:**
```bash
python main.py
```

**Quickstart:**
```bash
python quickstart.py
```

## VSCode Setup

1. Open VSCode in the project directory
2. Install Python extension
3. Select Python interpreter
4. Use F5 to run with debug configurations

## Production Deployment

For production deployment, see `deploy.py` for automated setup with Gunicorn and Nginx.

## Project Structure

```
SentryVision/
├── app.py                      # Web dashboard (Flask)
├── main.py                     # Desktop GUI (Tkinter)
├── quickstart.py              # Simplified interface
├── motion_detector.py         # Motion detection logic
├── roi_manager.py             # ROI selection and management
├── alert_system.py            # Alert generation
├── event_db.py                # Database management
├── config.py                  # Configuration settings
├── deploy.py                  # Production deployment script
├── templates/                 # Web interface templates
├── api/                       # API endpoints
├── logs/                      # Application logs
├── snapshots/                 # Event snapshots
├── recorded_streams/          # Video recordings
├── uploaded_videos/           # Uploaded video files
└── requirements.txt           # Python dependencies
```
