# Solar Plant Monitoring Dashboard

A complete IoT monitoring system for solar plants running on Raspberry Pi 4B with a real-time web dashboard, REST API backend, and automatic pump control.

## System Architecture

```
┌─────────────────────────────────────────────────────────────┐
│                    FRONTEND (React.js)                      │
│              Web Dashboard on Port 3000/localhost            │
├─────────────────────────────────────────────────────────────┤
│  • Live Data Cards (Voltage, Current, Power, etc.)          │
│  • Real-time Charts (Recharts)                              │
│  • Pump Control Panel                                       │
│  • Threshold Configuration                                  │
│  • System Status Indicator                                  │
│  • Responsive Design (Mobile & Desktop)                     │
└────────────────┬────────────────────────────────────────────┘
                 │ HTTP Polling (5 sec interval)
                 │ JSON REST API
                 ▼
┌─────────────────────────────────────────────────────────────┐
│              BACKEND (Flask REST API)                        │
│              API Server on Port 5000                         │
├─────────────────────────────────────────────────────────────┤
│  Routes:                                                    │
│  • GET /api/sensor-data          (Real-time readings)       │
│  • GET /api/historical-data      (Historical records)       │
│  • GET /api/system-status        (System health)            │
│  • POST /api/pump/toggle         (Manual pump control)      │
│  • GET/POST /api/thresholds      (Configuration)            │
│  • GET /api/alerts               (System alerts)            │
└────────────────┬────────────────────────────────────────────┘
                 │ Background Thread (2 sec loop)
                 │ Sensor Reading & Automation
                 ▼
┌─────────────────────────────────────────────────────────────┐
│            HARDWARE MANAGER (Raspberry Pi GPIO)             │
├─────────────────────────────────────────────────────────────┤
│ Sensors:                                                    │
│  • MCP3008 ADC (SPI) - Voltage & Current                    │
│  • DHT11 (GPIO 21) - Temperature & Humidity                 │
│  • LDR (Light Sensor) - Light Intensity                     │
│                                                             │
│ Actuators:                                                  │
│  • Relay Module (GPIO 17) - Pump Control                    │
│                                                             │
│ Data Storage:                                               │
│  • SQLite Database - 30 days history                         │
│  • In-memory Buffer - Last 1000 readings                    │
└─────────────────────────────────────────────────────────────┘
```

## Key Features

### 1. Real-Time Sensor Monitoring
- **Voltage**: Solar panel output voltage
- **Current**: Current output from panel
- **Power**: Calculated power (V × I)
- **Temperature**: DHT11 sensor (°C)
- **Humidity**: DHT11 sensor (%)
- **Light Intensity**: LDR sensor (LUX)

### 2. Automatic Pump Control
Pump automatically activates when:
- Light intensity is HIGH (sunny weather)
- Current is LOW (panel needs cleaning)

Manual override resets after 2 minutes, returning to automatic control.

### 3. Data Visualization
- Line charts for voltage, current, power trends
- Light intensity vs power comparison
- Real-time updates every 5 seconds
- Historical data display (last 50 readings)

### 4. System Configuration
- Adjustable thresholds for all sensors
- Manual pump control
- Alert system for anomalies
- Database persistence

### 5. Responsive Dashboard
- Mobile-friendly design
- Color-coded status indicators
- Intuitive UI with emojis
- Real-time alerts

## Hardware Setup

### Components Required
1. Raspberry Pi 4B
2. MCP3008 ADC (8-channel SPI)
3. DHT11 Temperature Sensor
4. LDR (Light Dependent Resistor) + Resistor (10kΩ)
5. ACS712-5A Current Sensor (or similar)
6. Relay Module (5V)
7. Breadboard & Jumper Wires

### Pin Configuration

```
Raspberry Pi GPIO Pins:
├── GPIO 17: Relay Control (Pump)
├── GPIO 21: DHT11 Data Line
├── SPI Bus (GPIO 10 MOSI, GPIO 9 MISO, GPIO 11 SCLK)
│   └── MCP3008 Chip Select: GPIO 8 (CE0)
│
└── MCP3008 ADC Channels:
    ├── Channel 0: Current Sensor
    ├── Channel 1: LDR (Light Sensor)
    ├── Channel 2: Voltage Divider
    └── Channels 3-7: Available
```

### Wiring Diagram

```
Current Sensor (ACS712-5A):
  GND → Pi GND
  VCC → Pi 5V
  OUT → MCP3008 Channel 0

LDR Circuit:
  +3.3V → LDR → MCP3008 Channel 1 → 10kΩ Resistor → GND

DHT11:
  GND → Pi GND
  VCC → Pi 3.3V
  DATA → Pi GPIO 21

Relay Module:
  GND → Pi GND
  VCC → Pi 5V
  IN1 → Pi GPIO 17
```

## Installation & Setup

### 1. Install Dependencies

**Backend:**
```bash
cd /home/pi/Desktop/solar/backend
pip install -r requirements.txt
```

**Frontend:**
```bash
cd /home/pi/Desktop/solar/frontend
npm install
```

### 2. Configure Hardware (on Raspberry Pi)

**Enable SPI:**
```bash
sudo raspi-config
# Navigate to: Interfacing Options → SPI → Yes
```

**Install pigpio daemon:**
```bash
sudo apt-get install pigpio python3-pigpio
sudo systemctl enable pigpiod
sudo systemctl start pigpiod
```

### 3. Start the System

**Terminal 1 - Backend API:**
```bash
cd /home/pi/Desktop/solar/backend
python3 app.py
# API will start on http://localhost:5000
```

**Terminal 2 - Frontend (Development):**
```bash
cd /home/pi/Desktop/solar/frontend
npm start
# Dashboard will open on http://localhost:3000
```

**Terminal 3 - Frontend (Production/Optional):**
```bash
cd /home/pi/Desktop/solar/frontend
npm run build
# Static files in build/ folder - serve with nginx
```

## API Endpoints

### Sensor Data

**Get Real-Time Data**
```
GET /api/sensor-data
Response: {
  "voltage": 20.5,
  "current": 0.35,
  "power": 7.18,
  "temperature": 42.5,
  "humidity": 35.2,
  "light_intensity": 750,
  "timestamp": "2026-02-05T10:30:45.123456"
}
```

**Get Historical Data**
```
GET /api/historical-data?minutes=120&limit=50
Response: [
  {...}, {...}, ...
]
```

### Pump Control

**Get Pump Status**
```
GET /api/pump/status
Response: {
  "pump_state": true,
  "manual_override": false,
  "timestamp": "2026-02-05T10:30:45.123456"
}
```

**Toggle Pump**
```
POST /api/pump/toggle
Response: {
  "pump_state": true,
  "message": "Pump turned ON"
}
```

**Set Pump State**
```
POST /api/pump/set
Body: {"state": true}
Response: {
  "pump_state": true,
  "message": "Pump turned ON"
}
```

### Configuration

**Get Thresholds**
```
GET /api/thresholds
Response: {
  "current_threshold": 0.2,
  "light_intensity_threshold": 300,
  "power_threshold": 50,
  "updated_at": "2026-02-05T10:30:45.123456"
}
```

**Update Thresholds**
```
POST /api/thresholds
Body: {
  "current_threshold": 0.3,
  "light_intensity_threshold": 400,
  "power_threshold": 60
}
Response: {same as GET}
```

### System Status

**Get System Status**
```
GET /api/system-status
Response: {
  "pump_state": true,
  "alert_state": false,
  "buffer_size": 150,
  "recent_alerts": [...],
  "timestamp": "2026-02-05T10:30:45.123456"
}
```

**Get Alerts**
```
GET /api/alerts?limit=50
Response: [
  {
    "timestamp": "...",
    "level": "warning",
    "message": "Pump activated: I=0.15A..."
  },
  ...
]
```

## File Structure

```
solar/
├── backend/
│   ├── app.py                 # Flask REST API
│   ├── hardware_manager.py    # Hardware interface
│   ├── requirements.txt       # Python dependencies
│   └── sensor_data.db        # SQLite database (auto-created)
│
├── frontend/
│   ├── public/
│   │   └── index.html        # HTML entry point
│   ├── src/
│   │   ├── index.js          # React entry point
│   │   ├── App.js            # Main app component
│   │   ├── App.css           # Global styles
│   │   ├── components/
│   │   │   ├── Dashboard.js  # Main dashboard
│   │   │   ├── LiveDataCards.js
│   │   │   ├── Charts.js
│   │   │   └── PumpControl.js
│   │   └── styles/
│   │       ├── Dashboard.css
│   │       ├── LiveDataCards.css
│   │       ├── Charts.css
│   │       └── PumpControl.css
│   └── package.json          # NPM dependencies
│
└── README.md                 # This file
```

## Automation Logic

The system runs an automatic control loop every 2 seconds:

```python
# Pump turns ON when BOTH conditions are true:
pump_on = (
    light_intensity > LIGHT_THRESHOLD  # Bright conditions
    AND
    current < CURRENT_THRESHOLD        # Panel needs cleaning
)

# Pump turns OFF when:
pump_off = (
    light_intensity <= LIGHT_THRESHOLD
    OR
    current >= CURRENT_THRESHOLD
)

# Manual override reverts after 120 seconds
if manual_override:
    time_elapsed = now - override_time
    if time_elapsed > 120:
        resume_auto_control()
```

## Troubleshooting

### API Connection Issues
- Ensure Flask server is running: `python3 app.py`
- Check firewall allows port 5000: `sudo ufw allow 5000`
- Verify CORS is enabled (already configured)

### Hardware Not Detected
- Check SPI is enabled: `raspi-config` → Interfacing → SPI
- Verify pigpio daemon: `ps aux | grep pigpio`
- Test GPIO: `gpio readall`

### Sensor Readings Incorrect
- Calibrate voltage divider ratio
- Adjust `VOLTAGE_CALIBRATION` in config
- Check current sensor zero voltage offset

### Database Issues
- Clear old data: `rm backend/sensor_data.db`
- Will be recreated automatically on startup

## Performance Tuning

### Reduce API Calls
```javascript
// In Dashboard.js, adjust polling interval:
const POLL_INTERVAL = 5000;  // milliseconds
```

### Optimize Database
```bash
# Vacuum database to optimize:
sqlite3 sensor_data.db "VACUUM;"
```

### Increase Historical Data Limit
```python
# In app.py, change buffer size:
data_buffer = deque(maxlen=5000)  # Increased from 1000
```

## Security Considerations

### For Production Deployment
1. Add API authentication (JWT tokens)
2. Enable HTTPS/SSL
3. Restrict API access to local network only
4. Use environment variables for sensitive config
5. Set Flask debug mode to False

### Example Production Config
```python
# app.py production setup
if __name__ == '__main__':
    app.run(
        host='127.0.0.1',     # Local only
        port=5000,
        debug=False,
        ssl_context='adhoc'   # Requires pyopenssl
    )
```

## Extending the System

### Add Email Alerts
```python
# In app.py, add SMTP configuration and alert handler
import smtplib
from email.mime.text import MIMEText

def send_alert_email(alert):
    # Implementation here
    pass
```

### Add Database Analytics
```python
# New endpoint for data analysis
@app.route('/api/analytics', methods=['GET'])
def get_analytics():
    # Calculate averages, peaks, trends
    pass
```

### Mobile App
- Use same REST API with Flutter/React Native
- Build iOS/Android apps

## License

Open source - free to use and modify for your projects

## Support

For issues and improvements, refer to the documentation above or check hardware connections first.

---

**Last Updated**: February 5, 2026
**Version**: 1.0.0
**Target Hardware**: Raspberry Pi 4B
