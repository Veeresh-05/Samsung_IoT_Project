# Solar Monitoring System - Deployment Guide

## Production Deployment on Raspberry Pi

This guide covers setting up the Solar Monitoring System for 24/7 production use on a Raspberry Pi 4B.

## Prerequisites

- Raspberry Pi 4B with 4GB RAM minimum
- Raspberry Pi OS (32-bit or 64-bit)
- microSD card (32GB recommended)
- Stable internet connection
- Properly assembled hardware (sensors and relay)

## Step 1: System Preparation

### Update OS
```bash
sudo apt update
sudo apt upgrade -y
sudo apt autoremove -y
```

### Install System Dependencies
```bash
sudo apt install -y \
  python3-pip \
  python3-venv \
  git \
  curl \
  htop \
  nano \
  build-essential \
  python3-dev \
  libc6-dev
```

### Enable Hardware Interfaces
```bash
sudo raspi-config
```
Navigate to:
- **Interfacing Options** → **SPI** → Enable
- **Interfacing Options** → **GPIO** → Enable
- **Network Options** → Configure WiFi (if needed)

### Reboot
```bash
sudo reboot
```

## Step 2: Install Backend

```bash
# Navigate to project
cd /home/pi/Desktop/solar/backend

# Create virtual environment
python3 -m venv venv
source venv/bin/activate

# Install dependencies
pip install --upgrade pip
pip install -r requirements.txt

# Test backend
python3 app.py &
sleep 3
curl http://localhost:5000/health
```

Expected output:
```json
{"status":"ok","timestamp":"...","service":"Solar Monitoring API"}
```

Kill the test process: `Ctrl+C`

## Step 3: Install Frontend

```bash
# Navigate to project
cd /home/pi/Desktop/solar/frontend

# Install dependencies
npm install

# Build production version
npm run build
```

This creates optimized static files in `frontend/build/`.

## Step 4: Setup systemd Services

### Backend Service

Create service file:
```bash
sudo nano /etc/systemd/system/solar-backend.service
```

Paste:
```ini
[Unit]
Description=Solar Panel Monitoring Backend API
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/Desktop/solar/backend
Environment="PATH=/home/pi/Desktop/solar/backend/venv/bin"
ExecStart=/home/pi/Desktop/solar/backend/venv/bin/python3 app.py
Restart=on-failure
RestartSec=10
StandardOutput=journal
StandardError=journal

[Install]
WantedBy=multi-user.target
```

### Frontend Service (nginx)

Install nginx:
```bash
sudo apt install -y nginx
```

Create nginx config:
```bash
sudo nano /etc/nginx/sites-available/solar-dashboard
```

Paste:
```nginx
server {
    listen 80 default_server;
    listen [::]:80 default_server;
    
    server_name _;
    
    root /home/pi/Desktop/solar/frontend/build;
    index index.html;
    
    # Frontend routes
    location / {
        try_files $uri $uri/ /index.html;
    }
    
    # API proxy to backend
    location /api/ {
        proxy_pass http://localhost:5000/api/;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
    
    # Health check
    location /health {
        proxy_pass http://localhost:5000/health;
    }
    
    # Gzip compression
    gzip on;
    gzip_types text/plain text/css text/javascript application/json application/javascript;
}
```

Enable nginx config:
```bash
sudo ln -s /etc/nginx/sites-available/solar-dashboard /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

## Step 5: Enable and Start Services

```bash
# Enable services
sudo systemctl daemon-reload
sudo systemctl enable solar-backend.service
sudo systemctl enable nginx

# Start services
sudo systemctl start solar-backend.service
sudo systemctl start nginx

# Check status
sudo systemctl status solar-backend.service
sudo systemctl status nginx
```

## Step 6: Verify Deployment

```bash
# Check backend is running
curl http://localhost:5000/health

# Check frontend is served
curl http://localhost/

# Check service logs
sudo journalctl -u solar-backend.service -f

# Check nginx logs
sudo tail -f /var/log/nginx/access.log
```

## Step 7: Access Dashboard

1. **From Raspberry Pi**:
   ```
   http://localhost
   ```

2. **From another device on same network**:
   ```
   http://<raspberry-pi-ip>
   # Example: http://192.168.1.100
   ```

3. **Find Raspberry Pi IP**:
   ```bash
   hostname -I
   ```

## Maintenance Tasks

### Monitor System Health

```bash
# Check service status
sudo systemctl status solar-backend.service

# View recent logs
sudo journalctl -u solar-backend.service -n 50

# Check resource usage
free -h
df -h
top -b -n 1 | head -15
```

### Backup Data

```bash
# Backup database daily
cd /home/pi/Desktop/solar/backend
cp sensor_data.db sensor_data.db.backup

# Or setup cron job
crontab -e
```

Add line:
```
0 2 * * * cp /home/pi/Desktop/solar/backend/sensor_data.db /home/pi/backups/sensor_data_$(date +\%Y\%m\%d).db
```

### Update Configuration

Edit thresholds via web interface or directly:

```bash
# Connect to database
sqlite3 /home/pi/Desktop/solar/backend/sensor_data.db

# View current thresholds
SELECT * FROM thresholds;

# Update thresholds
UPDATE thresholds SET current_threshold = 0.25 WHERE id = 1;
```

### Clean Old Data

```bash
# Remove data older than 30 days
sqlite3 /home/pi/Desktop/solar/backend/sensor_data.db \
  "DELETE FROM sensor_data WHERE timestamp < datetime('now', '-30 days');"

# Optimize database
sqlite3 /home/pi/Desktop/solar/backend/sensor_data.db "VACUUM;"
```

### Restart Services

```bash
# Restart backend
sudo systemctl restart solar-backend.service

# Restart frontend
sudo systemctl restart nginx

# Restart both
sudo systemctl restart solar-backend.service nginx
```

## Troubleshooting

### Backend Not Starting

```bash
# Check service status
sudo systemctl status solar-backend.service

# View error logs
sudo journalctl -u solar-backend.service -n 100

# Test manually
cd /home/pi/Desktop/solar/backend
source venv/bin/activate
python3 app.py
```

### Frontend Not Loading

```bash
# Check nginx status
sudo systemctl status nginx

# Test nginx config
sudo nginx -t

# Check nginx logs
sudo tail -f /var/log/nginx/error.log

# Rebuild frontend
cd /home/pi/Desktop/solar/frontend
npm run build
```

### Port Already in Use

```bash
# Find process using port 5000
sudo lsof -i :5000

# Find process using port 80
sudo lsof -i :80

# Kill process
sudo kill -9 <PID>
```

### High CPU Usage

```bash
# Check which process uses CPU
top

# If backend uses too much:
# Increase sensor read interval in app.py
# Reduce historical data queries
# Stop background cleanup tasks
```

### Database Corruption

```bash
# Backup corrupted database
mv /home/pi/Desktop/solar/backend/sensor_data.db /home/pi/Desktop/solar/backend/sensor_data.db.corrupted

# Restart backend - new database will be created
sudo systemctl restart solar-backend.service
```

## Performance Optimization

### Reduce Memory Usage

```python
# In backend/app.py, reduce buffer size:
data_buffer = deque(maxlen=500)  # Instead of 1000

# Reduce database queries:
"DATA_RETENTION_DAYS": 7  # Instead of 30
```

### Optimize Database

```bash
# Create index for faster queries
sqlite3 /home/pi/Desktop/solar/backend/sensor_data.db \
  "CREATE INDEX IF NOT EXISTS idx_timestamp ON sensor_data(timestamp);"
```

### Frontend Optimization

```bash
# Already optimized with:
# - React production build
# - Recharts chart optimization
# - CSS minification
# - Gzip compression via nginx
```

## Remote Access (Optional)

### Using SSH Tunnel

```bash
# On local machine
ssh -L 3000:localhost:80 pi@<raspberry-pi-ip>

# Then access: http://localhost:3000
```

### Using VPN (e.g., WireGuard)

```bash
sudo apt install wireguard
# Follow WireGuard setup guide
```

### Using Dynamic DNS

Set up if Raspberry Pi's IP changes frequently:
```bash
# Install ddclient
sudo apt install ddclient

# Configure /etc/ddclient.conf
```

## SSL/HTTPS Setup

### Generate Self-Signed Certificate

```bash
sudo openssl req -x509 -nodes -days 365 \
  -newkey rsa:2048 \
  -keyout /etc/nginx/solar.key \
  -out /etc/nginx/solar.crt
```

### Update nginx Configuration

Edit `/etc/nginx/sites-available/solar-dashboard`:

```nginx
server {
    listen 443 ssl default_server;
    listen [::]:443 ssl default_server;
    
    ssl_certificate /etc/nginx/solar.crt;
    ssl_certificate_key /etc/nginx/solar.key;
    
    # ... rest of config
}

# Redirect HTTP to HTTPS
server {
    listen 80;
    listen [::]:80;
    server_name _;
    return 301 https://$host$request_uri;
}
```

Restart nginx:
```bash
sudo systemctl restart nginx
```

## Automation

### Auto-update Database Cleanup

Create script `/home/pi/scripts/cleanup_db.sh`:

```bash
#!/bin/bash
sqlite3 /home/pi/Desktop/solar/backend/sensor_data.db \
  "DELETE FROM sensor_data WHERE timestamp < datetime('now', '-30 days');"
sqlite3 /home/pi/Desktop/solar/backend/sensor_data.db "VACUUM;"
```

Add to crontab:
```bash
crontab -e
```

Add line:
```
0 3 * * * /home/pi/scripts/cleanup_db.sh
```

### Auto-Reboot on Failure

```bash
crontab -e
```

Add:
```
*/5 * * * * systemctl is-active --quiet solar-backend.service || sudo reboot
```

## Monitoring & Alerts

### Setup Email Alerts (Optional)

```bash
# Install postfix
sudo apt install postfix
# Choose "Internet Site" option

# Configure alerting in backend/app.py
```

### Monitor with htop

```bash
sudo apt install htop
htop  # View real-time resource usage
```

### Remote Monitoring

Access dashboard from anywhere after setting up:
- VPN
- SSH tunnel
- Cloud reverse proxy
- Dynamic DNS + Port forwarding

## Disaster Recovery

### Full System Backup

```bash
# Backup everything
tar -czf /media/backup/solar_$(date +%Y%m%d).tar.gz \
  /home/pi/Desktop/solar

# Upload to cloud storage
# aws s3 cp solar_*.tar.gz s3://my-bucket/
```

### Database Backup

```bash
# Daily backup
0 2 * * * cp /home/pi/Desktop/solar/backend/sensor_data.db \
  /media/backup/sensor_data_$(date +\%Y\%m\%d).db
```

### Restore from Backup

```bash
# Restore database
cp /media/backup/sensor_data_20260205.db \
  /home/pi/Desktop/solar/backend/sensor_data.db

# Restart backend
sudo systemctl restart solar-backend.service
```

## Checklist

- [ ] Hardware properly connected and tested
- [ ] Raspberry Pi OS updated
- [ ] Backend dependencies installed
- [ ] Frontend built for production
- [ ] systemd services created and enabled
- [ ] nginx configured and running
- [ ] Dashboard accessible from network
- [ ] Services survive reboot
- [ ] Database backups setup
- [ ] Monitoring configured
- [ ] Documentation stored safely

## Support & Troubleshooting

Refer to:
- `README.md` - System overview
- `QUICKSTART.md` - Quick start guide
- `API_DOCUMENTATION.md` - API reference
- System logs: `sudo journalctl -u solar-backend.service -f`

---

**Deployment Date**: February 5, 2026
**Maintenance Schedule**: Weekly health check, Monthly database cleanup
