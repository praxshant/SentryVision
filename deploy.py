#!/usr/bin/env python3
"""
SentryVision Production Deployment Script
This script sets up SentryVision for production deployment with Gunicorn and systemd.
"""

import os
import sys
import subprocess
import shutil
import json
from pathlib import Path

class SentryVisionDeployer:
    def __init__(self):
        self.project_name = "SentryVision"
        self.project_dir = Path.cwd()
        self.user = os.getenv('USER', 'sentryvision')
        self.service_name = 'sentryvision'
        self.nginx_config_dir = '/etc/nginx/sites-available'
        self.nginx_sites_enabled = '/etc/nginx/sites-enabled'
        
    def check_requirements(self):
        """Check if system meets deployment requirements"""
        print("🔍 Checking system requirements...")
        
        # Check Python version
        python_version = sys.version_info
        if python_version < (3, 8):
            print("❌ Python 3.8+ required. Current version:", sys.version)
            return False
        
        # Check if running as root
        if os.geteuid() == 0:
            print("❌ Please don't run as root. Use a regular user with sudo privileges.")
            return False
        
        # Check if project files exist
        required_files = ['app.py', 'config.py', 'requirements.txt']
        for file in required_files:
            if not (self.project_dir / file).exists():
                print(f"❌ Required file not found: {file}")
                return False
        
        print("✅ System requirements met")
        return True
    
    def install_dependencies(self):
        """Install Python dependencies"""
        print("📦 Installing Python dependencies...")
        
        try:
            subprocess.run([
                sys.executable, '-m', 'pip', 'install', '--upgrade', 'pip'
            ], check=True, capture_output=True)
            
            subprocess.run([
                sys.executable, '-m', 'pip', 'install', '-r', 'requirements.txt'
            ], check=True, capture_output=True)
            
            print("✅ Dependencies installed successfully")
            return True
            
        except subprocess.CalledProcessError as e:
            print(f"❌ Failed to install dependencies: {e}")
            return False
    
    def create_gunicorn_config(self):
        """Create Gunicorn configuration file"""
        print("⚙️ Creating Gunicorn configuration...")
        
        gunicorn_config = f"""# Gunicorn configuration for {self.project_name}
import multiprocessing

# Server socket
bind = "127.0.0.1:5000"
backlog = 2048

# Worker processes
workers = multiprocessing.cpu_count() * 2 + 1
worker_class = "eventlet"
worker_connections = 1000
max_requests = 1000
max_requests_jitter = 50
preload_app = True

# Logging
accesslog = "/var/log/sentryvision/access.log"
errorlog = "/var/log/sentryvision/error.log"
loglevel = "info"
access_log_format = '%(h)s %(l)s %(u)s %(t)s "%(r)s" %(s)s %(b)s "%(f)s" "%(a)s"'

# Process naming
proc_name = "sentryvision"

# Server mechanics
daemon = False
pidfile = "/var/run/sentryvision/gunicorn.pid"
user = "{self.user}"
group = "{self.user}"
tmp_upload_dir = None

# SSL (uncomment and configure for HTTPS)
# keyfile = "/path/to/keyfile"
# certfile = "/path/to/certfile"

# Performance
timeout = 120
keepalive = 2
max_requests_jitter = 50
graceful_timeout = 30
"""
        
        config_path = self.project_dir / 'gunicorn.conf.py'
        with open(config_path, 'w') as f:
            f.write(gunicorn_config)
        
        print(f"✅ Gunicorn configuration created: {config_path}")
        return True
    
    def create_systemd_service(self):
        """Create systemd service file"""
        print("🔧 Creating systemd service...")
        
        service_content = f"""[Unit]
Description=SentryVision Surveillance System
After=network.target

[Service]
Type=notify
User={self.user}
Group={self.user}
WorkingDirectory={self.project_dir}
Environment=PATH={self.project_dir}/venv/bin
ExecStart={self.project_dir}/venv/bin/gunicorn --config gunicorn.conf.py app:app
ExecReload=/bin/kill -s HUP $MAINPID
KillMode=mixed
TimeoutStopSec=5
PrivateTmp=true
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
"""
        
        service_path = f"/tmp/{self.service_name}.service"
        with open(service_path, 'w') as f:
            f.write(service_content)
        
        print(f"✅ Systemd service file created: {service_path}")
        print("📝 To install the service, run:")
        print(f"   sudo cp {service_path} /etc/systemd/system/")
        print(f"   sudo systemctl daemon-reload")
        print(f"   sudo systemctl enable {self.service_name}")
        print(f"   sudo systemctl start {self.service_name}")
        
        return True
    
    def create_nginx_config(self):
        """Create Nginx configuration"""
        print("🌐 Creating Nginx configuration...")
        
        nginx_config = f"""server {{
    listen 80;
    server_name your-domain.com;  # Change this to your domain
    
    # Security headers
    add_header X-Frame-Options "SAMEORIGIN" always;
    add_header X-XSS-Protection "1; mode=block" always;
    add_header X-Content-Type-Options "nosniff" always;
    add_header Referrer-Policy "no-referrer-when-downgrade" always;
    add_header Content-Security-Policy "default-src 'self' http: https: data: blob: 'unsafe-inline'" always;
    
    # Gzip compression
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_proxied expired no-cache no-store private must-revalidate auth;
    gzip_types text/plain text/css text/xml text/javascript application/x-javascript application/xml+rss;
    
    # Client max body size
    client_max_body_size 500M;
    
    # Proxy to Gunicorn
    location / {{
        proxy_pass http://127.0.0.1:5000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
        proxy_cache_bypass $http_upgrade;
        
        # Timeouts
        proxy_connect_timeout 60s;
        proxy_send_timeout 60s;
        proxy_read_timeout 60s;
    }}
    
    # Static files
    location /static/ {{
        alias {self.project_dir}/static/;
        expires 30d;
        add_header Cache-Control "public, immutable";
    }}
    
    # Health check
    location /health {{
        access_log off;
        return 200 "healthy\\n";
        add_header Content-Type text/plain;
    }}
    
    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
    location /api/ {{
        limit_req zone=api burst=20 nodelay;
        proxy_pass http://127.0.0.1:5000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }}
}}
"""
        
        nginx_path = self.project_dir / 'nginx.conf'
        with open(nginx_path, 'w') as f:
            f.write(nginx_config)
        
        print(f"✅ Nginx configuration created: {nginx_path}")
        print("📝 To install the Nginx config, run:")
        print(f"   sudo cp {nginx_path} {self.nginx_config_dir}/sentryvision")
        print(f"   sudo ln -s {self.nginx_config_dir}/sentryvision {self.nginx_sites_enabled}/")
        print(f"   sudo nginx -t")
        print(f"   sudo systemctl reload nginx")
        
        return True
    
    def create_log_directories(self):
        """Create log directories"""
        print("📁 Creating log directories...")
        
        log_dirs = [
            "/var/log/sentryvision",
            "/var/run/sentryvision"
        ]
        
        for log_dir in log_dirs:
            try:
                os.makedirs(log_dir, exist_ok=True)
                # Change ownership if running with sudo
                if os.path.exists(log_dir):
                    subprocess.run(['sudo', 'chown', f'{self.user}:{self.user}', log_dir], 
                                 check=True, capture_output=True)
            except Exception as e:
                print(f"⚠️ Warning: Could not create {log_dir}: {e}")
        
        print("✅ Log directories created")
        return True
    
    def create_environment_file(self):
        """Create environment configuration file"""
        print("🔐 Creating environment configuration...")
        
        env_config = f"""# SentryVision Environment Configuration
# Copy this file to .env and modify as needed

# Flask settings
FLASK_ENV=production
FLASK_DEBUG=0
SECRET_KEY=your-secret-key-here-change-in-production

# Database settings
DATABASE_URL=sqlite:///events.db

# Email settings (optional)
SMTP_SERVER=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=your-email@gmail.com
SMTP_PASSWORD=your-app-password

# Logging
LOG_LEVEL=INFO
LOG_FILE=/var/log/sentryvision/sentryvision.log

# Performance
WORKER_PROCESSES=4
MAX_CONNECTIONS=1000
"""
        
        env_path = self.project_dir / '.env.example'
        with open(env_path, 'w') as f:
            f.write(env_config)
        
        print(f"✅ Environment configuration created: {env_path}")
        print("📝 Copy .env.example to .env and configure your settings")
        
        return True
    
    def create_monitoring_script(self):
        """Create monitoring and maintenance script"""
        print("📊 Creating monitoring script...")
        
        monitoring_script = f"""#!/bin/bash
# SentryVision Monitoring and Maintenance Script

PROJECT_DIR="{self.project_dir}"
LOG_DIR="/var/log/sentryvision"
SERVICE_NAME="{self.service_name}"

echo "🔍 SentryVision System Status Check"
echo "=================================="

# Check service status
echo "📋 Service Status:"
sudo systemctl status $SERVICE_NAME --no-pager -l

# Check logs
echo "📝 Recent Logs:"
if [ -f "$LOG_DIR/error.log" ]; then
    echo "Error Log (last 10 lines):"
    tail -n 10 "$LOG_DIR/error.log"
else
    echo "No error log found"
fi

# Check disk usage
echo "💾 Disk Usage:"
df -h "$PROJECT_DIR"

# Check memory usage
echo "🧠 Memory Usage:"
free -h

# Check process status
echo "⚙️ Process Status:"
ps aux | grep gunicorn | grep -v grep

# Database size
if [ -f "$PROJECT_DIR/events.db" ]; then
    echo "🗄️ Database Size:"
    ls -lh "$PROJECT_DIR/events.db"
fi

# Check for recent events
echo "📸 Recent Snapshots:"
find "$PROJECT_DIR/snapshots" -name "*.jpg" -type f -mtime -1 2>/dev/null | wc -l

echo "✅ Status check complete"
"""
        
        script_path = self.project_dir / 'monitor.sh'
        with open(script_path, 'w') as f:
            f.write(monitoring_script)
        
        # Make executable
        os.chmod(script_path, 0o755)
        
        print(f"✅ Monitoring script created: {script_path}")
        print("📝 Run './monitor.sh' to check system status")
        
        return True
    
    def deploy(self):
        """Run complete deployment"""
        print(f"🚀 Starting {self.project_name} deployment...")
        print("=" * 50)
        
        if not self.check_requirements():
            print("❌ Deployment failed: Requirements not met")
            return False
        
        steps = [
            ("Installing dependencies", self.install_dependencies),
            ("Creating Gunicorn config", self.create_gunicorn_config),
            ("Creating systemd service", self.create_systemd_service),
            ("Creating Nginx config", self.create_nginx_config),
            ("Creating log directories", self.create_log_directories),
            ("Creating environment config", self.create_environment_file),
            ("Creating monitoring script", self.create_monitoring_script),
        ]
        
        for step_name, step_func in steps:
            print(f"\n🔄 {step_name}...")
            if not step_func():
                print(f"❌ Failed: {step_name}")
                return False
        
        print("\n" + "=" * 50)
        print("🎉 Deployment completed successfully!")
        print("\n📋 Next steps:")
        print("1. Copy systemd service: sudo cp /tmp/sentryvision.service /etc/systemd/system/")
        print("2. Enable and start service: sudo systemctl enable sentryvision && sudo systemctl start sentryvision")
        print("3. Copy Nginx config: sudo cp nginx.conf /etc/nginx/sites-available/sentryvision")
        print("4. Enable Nginx site: sudo ln -s /etc/nginx/sites-available/sentryvision /etc/nginx/sites-enabled/")
        print("5. Test and reload Nginx: sudo nginx -t && sudo systemctl reload nginx")
        print("6. Configure firewall: sudo ufw allow 80/tcp")
        print("\n🔍 Monitor system: ./monitor.sh")
        print("📚 Check logs: sudo journalctl -u sentryvision -f")
        
        return True

def main():
    """Main deployment function"""
    deployer = SentryVisionDeployer()
    
    try:
        deployer.deploy()
    except KeyboardInterrupt:
        print("\n❌ Deployment interrupted by user")
        sys.exit(1)
    except Exception as e:
        print(f"\n❌ Deployment failed with error: {e}")
        sys.exit(1)

if __name__ == "__main__":
    main()
