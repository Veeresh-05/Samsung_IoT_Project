# Solar Monitoring Dashboard - Quick Start Guide

## Prerequisites
- Raspberry Pi 4B with Raspberry Pi OS installed
- Python 3.7+
- Node.js 14+ and npm
- Git (optional)

## Quick Setup (5 minutes)

### Step 1: Install Backend Dependencies
```bash
cd /home/pi/Desktop/solar/backend
pip install -r requirements.txt
```

### Step 2: Install Frontend Dependencies
```bash
cd /home/pi/Desktop/solar/frontend
npm install
```

### Step 3: Configure Hardware

**Enable SPI (if not already enabled):**
```bash
sudo raspi-config
# Navigate to: Interfacing Options → SPI → Enable
```

**Start pigpio daemon:**
```bash
sudo systemctl start pigpiod
```

### Step 4: Start Backend API (Terminal 1)
```bash
cd /home/pi/Desktop/solar/backend
python3 app.py
```

Expected output:
```
Initializing Solar Monitoring System...
Database initialized at /home/pi/Desktop/solar/backend/sensor_data.db
Hardware initialized successfully
Sensor thread started
Starting Flask API server on 0.0.0.0:5000
```

### Step 5: Start Frontend (Terminal 2)
```bash
cd /home/pi/Desktop/solar/frontend
npm start
```

Expected output:
```
Compiled successfully!

You can now view solar-monitoring-dashboard in the browser.

  Local:            http://localhost:3000
  On Your Network:  http://192.168.x.x:3000
```

### Step 6: Access Dashboard
- Open browser: `http://localhost:3000`
- Or from another device: `http://<raspberry-pi-ip>:3000`

## Simulation Mode

If hardware is not available, the system runs in simulation mode with mock data:

```bash
# Backend automatically detects missing hardware and switches to simulation
python3 app.py
# Look for: "Running in SIMULATION MODE - hardware not available"
```

## Default Configuration

### Thresholds
- **Current Threshold**: 0.2 A (pump triggers when < 0.2A)
- **Light Intensity Threshold**: 300 LUX (pump triggers when > 300 LUX)
- **Power Threshold**: 50 W

### Update Configuration
1. Open dashboard
2. Click "Edit" in Threshold Configuration panel
3. Update values
4. Click "Save"

## Troubleshooting

### Dashboard shows "Loading..." forever
- Check backend is running: `ps aux | grep app.py`
- Check API is accessible: `curl http://localhost:5000/health`
- Check browser console for errors (F12)

### "Failed to read sensor data" error
- Verify SPI is enabled: `ls /dev/spidev*`
- Check pigpio daemon: `ps aux | grep pigpio`
- Ensure GPIO pins are correctly connected

### Port already in use (5000 or 3000)
```bash
# Kill process using port 5000:
sudo lsof -i :5000 | tail -1 | awk '{print $2}' | xargs sudo kill -9

# Kill process using port 3000:
sudo lsof -i :3000 | tail -1 | awk '{print $2}' | xargs sudo kill -9
```

## File Locations

```
/home/pi/Desktop/solar/
├── backend/
│   ├── app.py
│   ├── hardware_manager.py
│   ├── requirements.txt
│   └── sensor_data.db (created on first run)
├── frontend/
│   ├── src/
│   ├── public/
│   ├── package.json
│   └── node_modules/ (created after npm install)
└── README.md
```

## Common Commands

### Restart Backend
```bash
# Kill the running process
Ctrl+C  # in the terminal running app.py

# Start again
python3 app.py
```

### Clear Historical Data
```bash
rm /home/pi/Desktop/solar/backend/sensor_data.db
# Database will be recreated on next backend start
```

### Check Backend Logs
```bash
# If running in background, view logs:
tail -f /var/log/solar_monitoring.log  # if configured with systemd
```

### Test API Endpoints

```bash
# Check health
curl http://localhost:5000/health

# Get sensor data
curl http://localhost:5000/api/sensor-data

# Get system status
curl http://localhost:5000/api/system-status

# Get thresholds
curl http://localhost:5000/api/thresholds

# Toggle pump
curl -X POST http://localhost:5000/api/pump/toggle

# Update thresholds
curl -X POST http://localhost:5000/api/thresholds \
  -H "Content-Type: application/json" \
  -d '{"current_threshold": 0.3, "light_intensity_threshold": 400}'
```

## Performance Tips

1. **Reduce Sensor Read Frequency** (if slow)
   - Edit `backend/app.py`
   - Change `"SENSOR_READ_INTERVAL": 2` to `5` or higher

2. **Limit Historical Data Display**
   - Edit `frontend/src/components/Charts.js`
   - Change `displayData = chartData.slice(-20)` to `slice(-10)`

3. **Clear Old Data Regularly**
   ```bash
   sqlite3 /home/pi/Desktop/solar/backend/sensor_data.db \
     "DELETE FROM sensor_data WHERE timestamp < datetime('now', '-7 days');"
   ```

## System as Service (Optional)

To run backend as a service on boot:

```bash
# Create service file
sudo nano /etc/systemd/system/solar-monitoring.service
```

Add:
```
[Unit]
Description=Solar Panel Monitoring
After=network.target

[Service]
Type=simple
User=pi
WorkingDirectory=/home/pi/Desktop/solar/backend
ExecStart=/usr/bin/python3 /home/pi/Desktop/solar/backend/app.py
Restart=on-failure
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Then:
```bash
sudo systemctl daemon-reload
sudo systemctl enable solar-monitoring
sudo systemctl start solar-monitoring
```

## Next Steps

1. **Verify Hardware**: Connect sensors and test readings
2. **Calibrate**: Adjust voltage divider ratio if voltage is incorrect
3. **Customize**: Modify thresholds based on your setup
4. **Monitor**: Watch pump activations and system performance
5. **Deploy**: Consider setting up as service for 24/7 monitoring

## Support Resources

- Raspberry Pi GPIO: https://pinout.xyz
- MCP3008 Documentation: https://www.adafruit.com/product/856
- DHT11 Guide: https://learn.adafruit.com/dht
- Flask Documentation: https://flask.palletsprojects.com

---

**Happy monitoring!** ☀️ 🚀
