# Solar Monitoring System - API Documentation

## Base URL
```
http://localhost:5000
```

## Authentication
Currently, no authentication is required. For production, implement JWT tokens.

## Response Format
All responses are JSON. Success responses include relevant data, error responses include an error message.

---

## Endpoints

### Health Check

#### `GET /health`
Check if API is running and responsive.

**Response (200 OK):**
```json
{
  "status": "ok",
  "timestamp": "2026-02-05T10:30:45.123456",
  "service": "Solar Monitoring API"
}
```

---

## Sensor Data Endpoints

### Get Real-Time Sensor Data

#### `GET /api/sensor-data`
Get current readings from all sensors.

**Query Parameters:** None

**Response (200 OK):**
```json
{
  "voltage": 20.5,
  "current": 0.35,
  "power": 7.18,
  "temperature": 42.5,
  "humidity": 35.2,
  "light_intensity": 750,
  "timestamp": "2026-02-05T10:30:45.123456"
}
```

**Response (503 Service Unavailable):**
```json
{
  "error": "No sensor data available yet"
}
```

**Example Usage:**
```bash
curl http://localhost:5000/api/sensor-data
```

**JavaScript/React:**
```javascript
const response = await fetch('http://localhost:5000/api/sensor-data');
const data = await response.json();
console.log(`Voltage: ${data.voltage}V, Current: ${data.current}A`);
```

---

### Get Historical Sensor Data

#### `GET /api/historical-data`
Get historical sensor readings with optional time range and limit.

**Query Parameters:**
- `minutes` (integer, optional): How many minutes back to retrieve (default: 120)
- `limit` (integer, optional): Maximum number of records to return (default: 50)

**Response (200 OK):**
```json
[
  {
    "timestamp": "2026-02-05T10:15:00.123456",
    "voltage": 20.2,
    "current": 0.32,
    "power": 6.46,
    "temperature": 41.2,
    "humidity": 36.5,
    "light_intensity": 725,
    "pump_state": false,
    "alert_triggered": false
  },
  {
    "timestamp": "2026-02-05T10:15:02.123456",
    "voltage": 20.3,
    "current": 0.33,
    "power": 6.70,
    "temperature": 41.5,
    "humidity": 36.2,
    "light_intensity": 740,
    "pump_state": false,
    "alert_triggered": false
  }
]
```

**Example Usage:**
```bash
# Get data from last 2 hours, maximum 100 records
curl "http://localhost:5000/api/historical-data?minutes=120&limit=100"

# Get data from last 24 hours
curl "http://localhost:5000/api/historical-data?minutes=1440&limit=500"
```

**JavaScript/React:**
```javascript
const response = await fetch('http://localhost:5000/api/historical-data?minutes=120&limit=50');
const history = await response.json();

// Calculate average voltage
const avgVoltage = history.reduce((sum, d) => sum + d.voltage, 0) / history.length;
console.log(`Average voltage: ${avgVoltage.toFixed(2)}V`);
```

---

## Pump Control Endpoints

### Get Pump Status

#### `GET /api/pump/status`
Get current pump state and override status.

**Response (200 OK):**
```json
{
  "pump_state": true,
  "manual_override": false,
  "timestamp": "2026-02-05T10:30:45.123456"
}
```

**Response Fields:**
- `pump_state` (boolean): True if pump is ON, false if OFF
- `manual_override` (boolean): True if manual override is active
- `timestamp` (string): ISO timestamp of reading

---

### Toggle Pump

#### `POST /api/pump/toggle`
Toggle pump ON/OFF (manual override, resets after 120 seconds).

**Request Body:** None (empty POST)

**Response (200 OK):**
```json
{
  "pump_state": true,
  "message": "Pump turned ON"
}
```

**Example Usage:**
```bash
curl -X POST http://localhost:5000/api/pump/toggle

# Toggle again to turn OFF
curl -X POST http://localhost:5000/api/pump/toggle
```

**JavaScript/React:**
```javascript
async function togglePump() {
  const response = await fetch('http://localhost:5000/api/pump/toggle', {
    method: 'POST'
  });
  const data = await response.json();
  console.log(`Pump is now ${data.pump_state ? 'ON' : 'OFF'}`);
}
```

---

### Set Pump State

#### `POST /api/pump/set`
Set pump to a specific state (ON or OFF) with manual override.

**Request Body:**
```json
{
  "state": true
}
```

**Parameters:**
- `state` (boolean, required): True to turn ON, false to turn OFF

**Response (200 OK):**
```json
{
  "pump_state": true,
  "message": "Pump turned ON"
}
```

**Response (400 Bad Request):**
```json
{
  "error": "Missing 'state' parameter"
}
```

**Example Usage:**
```bash
# Turn pump ON
curl -X POST http://localhost:5000/api/pump/set \
  -H "Content-Type: application/json" \
  -d '{"state": true}'

# Turn pump OFF
curl -X POST http://localhost:5000/api/pump/set \
  -H "Content-Type: application/json" \
  -d '{"state": false}'
```

**JavaScript/React:**
```javascript
async function setPumpState(shouldBeOn) {
  const response = await fetch('http://localhost:5000/api/pump/set', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ state: shouldBeOn })
  });
  const data = await response.json();
  return data;
}

// Usage
await setPumpState(true);   // Turn ON
await setPumpState(false);  // Turn OFF
```

---

## Configuration Endpoints

### Get Current Thresholds

#### `GET /api/thresholds`
Get current sensor threshold configuration.

**Response (200 OK):**
```json
{
  "current_threshold": 0.2,
  "light_intensity_threshold": 300,
  "power_threshold": 50,
  "updated_at": "2026-02-05T10:30:45.123456"
}
```

**Response Fields:**
- `current_threshold` (float): Amperes - pump triggers when current < this value
- `light_intensity_threshold` (float): LUX - pump triggers when light > this value
- `power_threshold` (float): Watts - threshold for low power detection
- `updated_at` (string): ISO timestamp of last update

**Example Usage:**
```bash
curl http://localhost:5000/api/thresholds
```

---

### Update Thresholds

#### `POST /api/thresholds`
Update sensor threshold configuration.

**Request Body:**
```json
{
  "current_threshold": 0.25,
  "light_intensity_threshold": 350,
  "power_threshold": 55
}
```

**Parameters (all optional):**
- `current_threshold` (float): New current threshold in Amps
- `light_intensity_threshold` (float): New light intensity threshold in LUX
- `power_threshold` (float): New power threshold in Watts

**Response (200 OK):**
```json
{
  "current_threshold": 0.25,
  "light_intensity_threshold": 350,
  "power_threshold": 55
}
```

**Response (400 Bad Request):**
```json
{
  "error": "Invalid parameter value"
}
```

**Example Usage:**
```bash
# Update only current threshold
curl -X POST http://localhost:5000/api/thresholds \
  -H "Content-Type: application/json" \
  -d '{"current_threshold": 0.25}'

# Update all thresholds
curl -X POST http://localhost:5000/api/thresholds \
  -H "Content-Type: application/json" \
  -d '{
    "current_threshold": 0.3,
    "light_intensity_threshold": 400,
    "power_threshold": 60
  }'
```

**JavaScript/React:**
```javascript
async function updateThresholds(newThresholds) {
  const response = await fetch('http://localhost:5000/api/thresholds', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(newThresholds)
  });
  const updated = await response.json();
  console.log('Thresholds updated:', updated);
  return updated;
}

// Usage
await updateThresholds({
  current_threshold: 0.25,
  light_intensity_threshold: 350,
  power_threshold: 55
});
```

---

## System Status Endpoints

### Get System Status

#### `GET /api/system-status`
Get overall system health and status.

**Response (200 OK):**
```json
{
  "pump_state": false,
  "alert_state": false,
  "buffer_size": 150,
  "recent_alerts": [
    {
      "timestamp": "2026-02-05T10:25:00.123456",
      "level": "warning",
      "message": "Pump activated: I=0.15A, P=3.05W, LDR=750"
    }
  ],
  "timestamp": "2026-02-05T10:30:45.123456"
}
```

**Response Fields:**
- `pump_state` (boolean): Current pump state
- `alert_state` (boolean): Whether system is in alert condition
- `buffer_size` (integer): Number of readings in memory buffer
- `recent_alerts` (array): Last 10 system alerts
- `timestamp` (string): Current server timestamp

---

### Get System Alerts

#### `GET /api/alerts`
Get system alerts and warnings.

**Query Parameters:**
- `limit` (integer, optional): Maximum alerts to return (default: 50)

**Response (200 OK):**
```json
[
  {
    "timestamp": "2026-02-05T10:25:00.123456",
    "level": "warning",
    "message": "Pump activated: I=0.15A, P=3.05W, LDR=750"
  },
  {
    "timestamp": "2026-02-05T09:45:00.123456",
    "level": "info",
    "message": "Pump deactivated: Performance optimal"
  },
  {
    "timestamp": "2026-02-05T09:15:00.123456",
    "level": "error",
    "message": "Sensor read error: DHT11 read failed"
  }
]
```

**Alert Levels:**
- `info`: Informational messages
- `warning`: Warning alerts (pump activated, thresholds updated)
- `error`: Error conditions

**Example Usage:**
```bash
# Get last 50 alerts
curl http://localhost:5000/api/alerts

# Get last 100 alerts
curl "http://localhost:5000/api/alerts?limit=100"
```

**JavaScript/React:**
```javascript
async function getAlerts(limit = 50) {
  const response = await fetch(`http://localhost:5000/api/alerts?limit=${limit}`);
  const alerts = await response.json();
  
  // Filter errors
  const errors = alerts.filter(a => a.level === 'error');
  console.log(`Found ${errors.length} error alerts`);
  
  return alerts;
}
```

---

## Error Responses

### Standard Error Response

All error responses follow this format:

```json
{
  "error": "Description of what went wrong"
}
```

### Common HTTP Status Codes

| Status | Meaning | Example |
|--------|---------|---------|
| 200 | OK | Request successful |
| 400 | Bad Request | Missing required parameter |
| 404 | Not Found | Invalid endpoint |
| 500 | Server Error | Internal server error |
| 503 | Service Unavailable | Hardware not ready |

---

## Rate Limiting & Performance

- **No rate limiting** currently implemented
- **Recommended polling interval**: 5 seconds for real-time updates
- **Database cleanup**: Automatic after 30 days
- **Buffer size**: Keeps 1000 most recent readings in memory

---

## Integration Examples

### Python Client
```python
import requests
import time

API_URL = 'http://localhost:5000/api'

# Get sensor data
response = requests.get(f'{API_URL}/sensor-data')
data = response.json()
print(f"Voltage: {data['voltage']}V")

# Toggle pump
response = requests.post(f'{API_URL}/pump/toggle')
print(response.json()['message'])

# Update thresholds
response = requests.post(
    f'{API_URL}/thresholds',
    json={'current_threshold': 0.3}
)
print("Thresholds updated")
```

### JavaScript Polling
```javascript
async function pollSensorData() {
  setInterval(async () => {
    const response = await fetch('http://localhost:5000/api/sensor-data');
    const data = await response.json();
    
    console.log(`V: ${data.voltage}V, I: ${data.current}A, T: ${data.temperature}°C`);
    
    // Update UI
    updateDashboard(data);
  }, 5000); // Poll every 5 seconds
}

pollSensorData();
```

### Node.js/Express
```javascript
const express = require('express');
const app = express();

app.get('/proxy/sensor-data', async (req, res) => {
  const response = await fetch('http://localhost:5000/api/sensor-data');
  const data = await response.json();
  res.json(data);
});

app.listen(3000, () => {
  console.log('Proxy server running on port 3000');
});
```

---

## Troubleshooting

### API Returns 503 "No sensor data available yet"
- Backend just started, wait 2-3 seconds for first reading
- Check backend is still running
- Check sensors are properly connected

### API Returns 404
- Verify endpoint path is correct
- Check Flask app is listening on port 5000
- Try base URL: `curl http://localhost:5000/health`

### API Connection Refused
- Check backend is running: `ps aux | grep app.py`
- Verify port 5000 is open: `sudo netstat -tlnp | grep 5000`
- Try: `curl http://localhost:5000/health`

### Thresholds Not Updating
- Verify POST request includes JSON header
- Check all parameters are valid numbers
- Verify request body is valid JSON

---

## Testing with curl

```bash
# Test health
curl http://localhost:5000/health

# Get all data
curl http://localhost:5000/api/sensor-data
curl http://localhost:5000/api/system-status
curl http://localhost:5000/api/thresholds

# Control pump
curl -X POST http://localhost:5000/api/pump/toggle

# Update config
curl -X POST http://localhost:5000/api/thresholds \
  -H "Content-Type: application/json" \
  -d '{"current_threshold": 0.25}'

# Get alerts
curl http://localhost:5000/api/alerts?limit=100
```

---

**API Version**: 1.0.0
**Last Updated**: February 5, 2026
