"""
Solar Panel Monitoring System - Flask Backend API
Integrates with Raspberry Pi hardware (MCP3008, DHT11, Relay)
Provides REST endpoints for sensor data, historical data, and pump control
"""

from flask import Flask, jsonify, request
from flask_cors import CORS
from datetime import datetime, timedelta
import sqlite3
import json
import time
import threading
from collections import deque
import logging
import os

from hardware_manager import HardwareManager

# ============== FLASK APP SETUP ==============
app = Flask(__name__)
CORS(app)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ============== CONFIGURATION ==============
CONFIG = {
    "CURRENT_THRESHOLD": 0.2,      # Amps - trigger pump if current below this
    "LIGHT_INTENSITY_THRESHOLD": 300,  # Light level - trigger pump if light above this
    "POWER_THRESHOLD": 50,         # Watts - trigger pump if power below this
    "SENSOR_READ_INTERVAL": 2,     # seconds between sensor reads
    "DATA_RETENTION_DAYS": 30,     # days to keep historical data
    "VOLTAGE_CALIBRATION": 1.0,    # calibration factor for voltage readings
    "CURRENT_SENSITIVITY": 0.185,  # from reference code
    "CURRENT_ZERO_VOLTAGE": 2.56,  # from reference code
    "CURRENT_VREF": 3.3,           # reference voltage
    "PUMP_OVERRIDE_TIMEOUT": 600,  # seconds manual override lasts (10 minutes)
}

# ============== GLOBAL STATE ==============
hardware = None
data_buffer = deque(maxlen=1000)  # In-memory buffer for recent data
pump_state = False
pump_manual_override = False
pump_override_timestamp = 0
system_alerts = []
sensor_thread = None
should_run = True
data_lock = threading.Lock()

# ============== DATABASE INITIALIZATION ==============
def init_database():
    """Initialize SQLite database for historical data"""
    db_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sensor_data.db')
    conn = sqlite3.connect(db_path)
    c = conn.cursor()
    
    # Sensor data table
    c.execute('''CREATE TABLE IF NOT EXISTS sensor_data (
        id INTEGER PRIMARY KEY AUTOINCREMENT,
        timestamp TEXT,
        voltage REAL,
        current REAL,
        power REAL,
        temperature REAL,
        humidity REAL,
        light_intensity INTEGER,
        pump_state INTEGER,
        alert_triggered INTEGER
    )''')
    
    # Thresholds configuration table
    c.execute('''CREATE TABLE IF NOT EXISTS thresholds (
        id INTEGER PRIMARY KEY,
        current_threshold REAL,
        light_intensity_threshold INTEGER,
        power_threshold REAL,
        updated_at TEXT
    )''')
    
    # Initialize default thresholds if not exists
    c.execute('SELECT COUNT(*) FROM thresholds')
    if c.fetchone()[0] == 0:
        c.execute('''INSERT INTO thresholds 
            (id, current_threshold, light_intensity_threshold, power_threshold, updated_at)
            VALUES (1, ?, ?, ?, ?)''',
            (CONFIG["CURRENT_THRESHOLD"], CONFIG["LIGHT_INTENSITY_THRESHOLD"], 
             CONFIG["POWER_THRESHOLD"], datetime.now().isoformat()))
    
    conn.commit()
    conn.close()
    logger.info(f"Database initialized at {db_path}")

def get_db_path():
    """Get the absolute path to the database"""
    db_dir = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(db_dir, 'sensor_data.db')

def populate_initial_data():
    """Populate initial historical data if database is empty"""
    try:
        conn = sqlite3.connect(get_db_path())
        c = conn.cursor()
        
        # Check if we have data
        c.execute('SELECT COUNT(*) FROM sensor_data')
        if c.fetchone()[0] == 0:
            logger.info("Populating initial historical data...")
            import random
            
            # Generate 50 data points for the last 100 minutes
            base_time = datetime.now() - timedelta(minutes=100)
            
            for i in range(50):
                timestamp = (base_time + timedelta(minutes=i*2)).isoformat()
                
                # Simulate realistic solar data with day/night cycle
                hour = (base_time + timedelta(minutes=i*2)).hour
                if 6 <= hour <= 18:  # Daytime
                    voltage = 18 + random.uniform(-2, 3)
                    current = 0.4 + random.uniform(-0.1, 0.2)
                else:  # Nighttime
                    voltage = 5 + random.uniform(-1, 1)
                    current = 0.05 + random.uniform(-0.02, 0.02)
                
                power = voltage * current
                temperature = 25 + random.uniform(-5, 10)
                humidity = 60 + random.uniform(-20, 20)
                light_intensity = max(0, int(800 * (1 if 6 <= hour <= 18 else 0.1) + random.uniform(-100, 100)))
                
                c.execute('''INSERT INTO sensor_data 
                    (timestamp, voltage, current, power, temperature, humidity, 
                     light_intensity, pump_state, alert_triggered)
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
                    (timestamp, voltage, current, power, temperature, humidity,
                     light_intensity, 0, 0))
            
            conn.commit()
            logger.info("Initial historical data populated")
        
        conn.close()
    except Exception as e:
        logger.error(f"Error populating initial data: {e}")

def save_sensor_data(data):
    """Save sensor data to SQLite database"""
    try:
        conn = sqlite3.connect(get_db_path())
        c = conn.cursor()
        
        c.execute('''INSERT INTO sensor_data 
            (timestamp, voltage, current, power, temperature, humidity, 
             light_intensity, pump_state, alert_triggered)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)''',
            (data['timestamp'], data['voltage'], data['current'], data['power'],
             data['temperature'], data['humidity'], data['light_intensity'],
             int(data.get('pump_state', 0)), int(data.get('alert_triggered', 0))))
        
        # Cleanup old data
        cutoff_date = (datetime.now() - timedelta(days=CONFIG["DATA_RETENTION_DAYS"])).isoformat()
        c.execute('DELETE FROM sensor_data WHERE timestamp < ?', (cutoff_date,))
        
        conn.commit()
        conn.close()
    except Exception as e:
        logger.error(f"Error saving sensor data: {e}")

# ============== SENSOR READING THREAD ==============
def sensor_read_loop():
    """Background thread that continuously reads sensors and applies automation logic"""
    global pump_state, pump_manual_override, pump_override_timestamp, system_alerts
    
    logger.info("Sensor read loop started")
    
    while should_run:
        try:
            # Read all sensors
            sensor_data = hardware.read_all_sensors()
            
            if sensor_data:
                # Calculate power
                sensor_data['power'] = sensor_data['voltage'] * sensor_data['current']
                sensor_data['timestamp'] = datetime.now().isoformat()
                
                with data_lock:
                    sensor_data['pump_state'] = pump_state
                    # Add to buffer
                    data_buffer.append(sensor_data)
                
                # Save to database
                save_sensor_data(sensor_data)
                
                # Check automation conditions
                check_and_apply_automation(sensor_data)
                
                logger.info(f"Sensors: V={sensor_data['voltage']:.2f}V "
                           f"I={sensor_data['current']:.2f}A "
                           f"T={sensor_data['temperature']:.1f}°C "
                           f"LDR={sensor_data['light_intensity']}")
            
            time.sleep(CONFIG["SENSOR_READ_INTERVAL"])
            
        except Exception as e:
            logger.error(f"Error in sensor read loop: {e}")
            with data_lock:
                system_alerts.append({
                    "timestamp": datetime.now().isoformat(),
                    "level": "error",
                    "message": f"Sensor read error: {e}"
                })
            time.sleep(5)

def check_and_apply_automation(sensor_data):
    """Check automation conditions and control pump accordingly"""
    global pump_state, pump_manual_override, pump_override_timestamp, system_alerts
    
    # Check if manual override has timed out (minimal lock time)
    with data_lock:
        if pump_manual_override:
            elapsed = time.time() - pump_override_timestamp
            if elapsed > CONFIG["PUMP_OVERRIDE_TIMEOUT"]:
                pump_manual_override = False
                logger.info("Manual pump override timeout, resuming auto control")
        
        # If manual override is active, don't change pump
        if pump_manual_override:
            return
    
    # Get current thresholds from database (outside lock)
    try:
        conn = sqlite3.connect(get_db_path())
        c = conn.cursor()
        c.execute('SELECT current_threshold, light_intensity_threshold, power_threshold FROM thresholds WHERE id=1')
        thresholds = c.fetchone()
        conn.close()
    except Exception as e:
        logger.error(f"Error reading thresholds: {e}")
        return
    
    if not thresholds:
        return
    
    current_thresh, light_thresh, power_thresh = thresholds
    
    # Automation logic: Turn ON pump when solar performance is LOW
    # This helps when panels need cleaning or weather is poor
    # Turn OFF pump when performance improves
    alert_triggered = False
    
    # LOW performance condition: low power OR low light (cloudy/dirty panels)
    performance_low = (
        sensor_data['power'] < power_thresh or           # Low power output
        sensor_data['light_intensity'] < light_thresh    # Low light (cloudy/dirty)
    )
    
    should_pump_on = performance_low  # Turn pump ON when performance is low
    alert_triggered = should_pump_on
    sensor_data['alert_triggered'] = alert_triggered
    
    # Apply with hysteresis to avoid flickering
    with data_lock:
        current_state = pump_state
    
    if should_pump_on and not current_state:
        try:
            hardware.set_relay(True)
            with data_lock:
                pump_state = True
                system_alerts.append({
                    "timestamp": datetime.now().isoformat(),
                    "level": "warning",
                    "message": f"Pump activated: Low performance detected! P={sensor_data['power']:.1f}W, "
                              f"LDR={sensor_data['light_intensity']}, I={sensor_data['current']:.2f}A"
                })
            logger.info("Pump activated: Solar performance is LOW")
        except Exception as e:
            logger.error(f"Error activating pump: {e}")
            
    elif not should_pump_on and current_state:
        try:
            hardware.set_relay(False)
            with data_lock:
                pump_state = False
                system_alerts.append({
                    "timestamp": datetime.now().isoformat(),
                    "level": "info",
                    "message": "Pump deactivated: Performance optimal"
                })
            logger.info("Pump deactivated by automation")
        except Exception as e:
            logger.error(f"Error deactivating pump: {e}")

def set_pump_state_manually(state):
    """Set pump state via relay control (manual override)"""
    global pump_state, pump_manual_override, pump_override_timestamp, system_alerts
    
    try:
        hardware.set_relay(state)
        with data_lock:
            pump_state = state
            pump_manual_override = True
            pump_override_timestamp = time.time()
        logger.info(f"Pump manually set to {'ON' if state else 'OFF'} - Manual override active for {CONFIG['PUMP_OVERRIDE_TIMEOUT']}s")
        with data_lock:
            system_alerts.append({
                "timestamp": datetime.now().isoformat(),
                "level": "info",
                "message": f"Pump manually {'turned ON' if state else 'turned OFF'} by user"
            })
    except Exception as e:
        logger.error(f"Error setting pump state: {e}")
        with data_lock:
            system_alerts.append({
                "timestamp": datetime.now().isoformat(),
                "level": "error",
                "message": f"Failed to control pump: {e}"
            })

# ============== REST API ENDPOINTS ==============

@app.route('/api/sensor-data', methods=['GET'])
def get_sensor_data():
    """Get current sensor readings (real-time)"""
    try:
        with data_lock:
            if not data_buffer:
                return jsonify({"error": "No sensor data available yet"}), 503
            
            latest = data_buffer[-1]
            return jsonify({
                "voltage": round(latest['voltage'], 2),
                "current": round(latest['current'], 3),
                "power": round(latest['power'], 2),
                "temperature": round(latest['temperature'], 1),
                "humidity": round(latest['humidity'], 1),
                "light_intensity": latest['light_intensity'],
                "timestamp": latest['timestamp']
            })
    except Exception as e:
        logger.error(f"Error getting sensor data: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/historical-data', methods=['GET'])
def get_historical_data():
    """Get historical sensor data with optional time range"""
    try:
        minutes = request.args.get('minutes', default=120, type=int)
        limit = request.args.get('limit', default=50, type=int)
        
        conn = sqlite3.connect(get_db_path())
        c = conn.cursor()
        
        cutoff_time = (datetime.now() - timedelta(minutes=minutes)).isoformat()
        c.execute('''SELECT timestamp, voltage, current, power, temperature, 
                           humidity, light_intensity, pump_state, alert_triggered
                    FROM sensor_data 
                    WHERE timestamp > ?
                    ORDER BY timestamp ASC
                    LIMIT ?''', (cutoff_time, limit))
        
        rows = c.fetchall()
        conn.close()
        
        data = []
        for row in rows:
            data.append({
                "timestamp": row[0],
                "voltage": row[1],
                "current": row[2],
                "power": row[3],
                "temperature": row[4],
                "humidity": row[5],
                "light_intensity": row[6],
                "pump_state": bool(row[7]),
                "alert_triggered": bool(row[8])
            })
        
        return jsonify(data)
    except Exception as e:
        logger.error(f"Error getting historical data: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/pump/status', methods=['GET'])
def get_pump_status():
    """Get current pump state"""
    with data_lock:
        state = pump_state
    return jsonify({
        "pump_state": state,
        "manual_override": pump_manual_override,
        "timestamp": datetime.now().isoformat()
    })

@app.route('/api/pump/toggle', methods=['POST'])
def toggle_pump():
    """Toggle pump state manually"""
    try:
        with data_lock:
            new_state = not pump_state
            current_override = pump_manual_override
        
        logger.info(f"Toggle request: pump_state={pump_state}, new_state={new_state}, override_active={current_override}")
        set_pump_state_manually(new_state)
        
        with data_lock:
            confirmed_state = pump_state
            override_active = pump_manual_override
        
        logger.info(f"Toggle result: confirmed_state={confirmed_state}, override_active={override_active}")
        
        return jsonify({
            "pump_state": confirmed_state,
            "manual_override": override_active,
            "message": f"Pump {'turned ON' if new_state else 'turned OFF'}"
        })
    except Exception as e:
        logger.error(f"Error toggling pump: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/pump/set', methods=['POST'])
def set_pump():
    """Manually control pump (manual override)"""
    try:
        data = request.get_json()
        if 'state' not in data:
            return jsonify({"error": "Missing 'state' parameter"}), 400
        
        state = data['state']
        logger.info(f"Set pump request: state={state}")
        set_pump_state_manually(state)
        
        with data_lock:
            confirmed_state = pump_state
            override_active = pump_manual_override
        
        logger.info(f"Set pump result: confirmed_state={confirmed_state}, override_active={override_active}")
        
        return jsonify({
            "pump_state": confirmed_state,
            "manual_override": override_active,
            "message": f"Pump {'turned ON' if state else 'turned OFF'}"
        })
    except Exception as e:
        logger.error(f"Error setting pump: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/thresholds', methods=['GET'])
def get_thresholds():
    """Get current threshold configuration"""
    try:
        conn = sqlite3.connect(get_db_path())
        c = conn.cursor()
        c.execute('SELECT current_threshold, light_intensity_threshold, power_threshold, updated_at FROM thresholds WHERE id=1')
        row = c.fetchone()
        conn.close()
        
        if not row:
            return jsonify({"error": "Thresholds not found"}), 404
        
        return jsonify({
            "current_threshold": row[0],
            "light_intensity_threshold": row[1],
            "power_threshold": row[2],
            "updated_at": row[3]
        })
    except Exception as e:
        logger.error(f"Error getting thresholds: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/thresholds', methods=['POST'])
def update_thresholds():
    """Update threshold configuration"""
    try:
        data = request.get_json()
        
        conn = sqlite3.connect(get_db_path())
        c = conn.cursor()
        
        current_thresh = data.get('current_threshold', CONFIG["CURRENT_THRESHOLD"])
        light_thresh = data.get('light_intensity_threshold', CONFIG["LIGHT_INTENSITY_THRESHOLD"])
        power_thresh = data.get('power_threshold', CONFIG["POWER_THRESHOLD"])
        
        c.execute('''UPDATE thresholds 
                     SET current_threshold=?, light_intensity_threshold=?, power_threshold=?, updated_at=?
                     WHERE id=1''',
                 (current_thresh, light_thresh, power_thresh, datetime.now().isoformat()))
        
        conn.commit()
        conn.close()
        
        with data_lock:
            system_alerts.append({
                "timestamp": datetime.now().isoformat(),
                "level": "info",
                "message": "Thresholds updated"
            })
        
        logger.info("Thresholds updated")
        
        return jsonify({
            "current_threshold": current_thresh,
            "light_intensity_threshold": light_thresh,
            "power_threshold": power_thresh
        })
    except Exception as e:
        logger.error(f"Error updating thresholds: {e}")
        return jsonify({"error": str(e)}), 500

@app.route('/api/system-status', methods=['GET'])
def get_system_status():
    """Get overall system status"""
    with data_lock:
        alerts = system_alerts[-10:] if system_alerts else []
        buffer_size = len(data_buffer)
        state = pump_state
    
    return jsonify({
        "pump_state": state,
        "alert_state": pump_manual_override,
        "buffer_size": buffer_size,
        "recent_alerts": alerts,
        "timestamp": datetime.now().isoformat()
    })

@app.route('/api/alerts', methods=['GET'])
def get_alerts():
    """Get system alerts and warnings"""
    limit = request.args.get('limit', default=50, type=int)
    with data_lock:
        alerts = system_alerts[-limit:] if system_alerts else []
    return jsonify(alerts)

@app.route('/health', methods=['GET'])
def health_check():
    """Health check endpoint"""
    return jsonify({
        "status": "ok",
        "timestamp": datetime.now().isoformat(),
        "service": "Solar Monitoring API"
    }), 200

# ============== ERROR HANDLERS ==============
@app.errorhandler(404)
def not_found(error):
    return jsonify({"error": "Endpoint not found"}), 404

@app.errorhandler(500)
def server_error(error):
    return jsonify({"error": "Internal server error"}), 500

# ============== STARTUP/SHUTDOWN ==============
def shutdown_handler():
    """Graceful shutdown"""
    global should_run, hardware
    logger.info("Shutting down...")
    should_run = False
    if hardware:
        try:
            hardware.cleanup()
        except:
            pass
    if sensor_thread:
        sensor_thread.join(timeout=5)

if __name__ == '__main__':
    try:
        # Initialize
        logger.info("=" * 60)
        logger.info("Initializing Solar Monitoring System...")
        logger.info("=" * 60)
        
        init_database()
        populate_initial_data()
        
        hardware = HardwareManager(CONFIG)
        logger.info("Hardware initialized successfully")
        
        # Start sensor reading thread
        sensor_thread = threading.Thread(target=sensor_read_loop, daemon=False)
        sensor_thread.start()
        logger.info("Sensor thread started")
        
        # Start Flask app
        logger.info("Starting Flask API server on 0.0.0.0:5000")
        app.run(host='0.0.0.0', port=5000, debug=False, threaded=True)
        
    except KeyboardInterrupt:
        logger.info("Received interrupt signal")
        shutdown_handler()
    except Exception as e:
        logger.error(f"Fatal error: {e}")
        shutdown_handler()
