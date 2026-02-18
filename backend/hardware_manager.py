"""
Hardware Manager for Raspberry Pi Solar Monitoring System
Handles MCP3008 ADC, DHT11 temperature sensor, and relay control
"""

import logging
import time
import random

logger = logging.getLogger(__name__)

try:
    import RPi.GPIO as GPIO
    import spidev
    HAS_GPIO = True
except ImportError:
    HAS_GPIO = False
    logger.warning("GPIO modules not available - running in simulation mode")

try:
    from pigpio_dht import DHT11
    HAS_DHT = True
except ImportError:
    HAS_DHT = False
    logger.warning("DHT11 module not available")


class HardwareManager:
    """
    Manages all hardware interactions for the solar monitoring system.
    Supports simulation mode for testing on non-RPi systems.
    """
    
    def __init__(self, config):
        """
        Initialize hardware manager
        
        Args:
            config: Configuration dictionary with thresholds and calibration
        """
        self.config = config
        self.simulation_mode = not HAS_GPIO
        
        if self.simulation_mode:
            logger.info("Running in SIMULATION MODE - hardware not available")
            self._init_simulation()
        else:
            self._init_hardware()
    
    def _init_simulation(self):
        """Initialize simulation mode with mock sensor values"""
        self.voltage_sim = 20.0
        self.current_sim = 0.5
        self.temp_sim = 35.0
        self.ldr_sim = 800
        self.relay_state_sim = False  # Simulate pump state
    
    def _init_hardware(self):
        """Initialize actual Raspberry Pi hardware"""
        try:
            # ============ GPIO SETUP ============
            GPIO.setmode(GPIO.BCM)
            GPIO.setwarnings(False)
            
            # Relay control pin (GPIO 16) - connected to 5V adapter via relay module
            self.RELAY_PIN = 16
            GPIO.setup(self.RELAY_PIN, GPIO.OUT, initial=GPIO.LOW)
            logger.info("Relay GPIO initialized on pin 16 (5V pump relay)")
            
            # ============ SPI (MCP3008) SETUP ============
            self.spi = spidev.SpiDev()
            self.spi.open(0, 0)  # Bus 0, Device 0
            self.spi.max_speed_hz = 1350000
            self.MCP3008_VREF = 3.3
            self.MCP3008_MAX = 1023.0
            logger.info("SPI/MCP3008 initialized")
            
            # ============ DHT11 SETUP ============
            if HAS_DHT:
                self.dht_sensor = DHT11(21)  # GPIO 21
                logger.info("DHT11 sensor initialized on GPIO 21")
            
            self.simulation_mode = False
            
        except Exception as e:
            logger.error(f"Hardware initialization failed: {e}")
            logger.warning("Falling back to simulation mode")
            self.simulation_mode = True
            self._init_simulation()
    
    def read_adc(self, channel):
        """
        Read analog value from MCP3008 ADC
        
        Args:
            channel: ADC channel (0-7)
            
        Returns:
            Digital value (0-1023)
        """
        if self.simulation_mode or not HAS_GPIO:
            # Return simulated values
            if channel == 0:
                return 512 + (self.current_sim * 50)
            elif channel == 1:
                return self.ldr_sim
            return 500
        
        try:
            # MCP3008 SPI communication
            adc_cmd = [1, (8 + channel) << 4, 0]
            result = self.spi.xfer2(adc_cmd)
            digital_value = ((result[1] & 3) << 8) + result[2]
            return digital_value
        except Exception as e:
            logger.error(f"Error reading ADC channel {channel}: {e}")
            return 0
    
    def read_voltage(self):
        """
        Read solar panel voltage
        Uses voltage divider circuit on ADC channel 2
        Assuming 20V max input with voltage divider
        
        Returns:
            Voltage in volts
        """
        if self.simulation_mode:
            # Simulate with slight variation
            self.voltage_sim += (random.uniform(-0.5, 0.5))
            self.voltage_sim = max(10, min(25, self.voltage_sim))
            return self.voltage_sim
        
        try:
            adc_val = self.read_adc(2)  # Voltage on channel 2
            # Assuming voltage divider: 30V -> 3.3V
            # Adjust the factor based on your voltage divider ratio
            voltage = (adc_val / self.MCP3008_MAX) * self.MCP3008_VREF * 10
            return voltage * self.config['VOLTAGE_CALIBRATION']
        except Exception as e:
            logger.error(f"Error reading voltage: {e}")
            return 0.0
    
    def read_current(self):
        """
        Read current sensor (ACS712-5A or similar)
        
        Returns:
            Current in amperes
        """
        if self.simulation_mode:
            # Simulate with slight variation
            self.current_sim += (random.uniform(-0.05, 0.05))
            self.current_sim = max(0, min(5, self.current_sim))
            return self.current_sim
        
        try:
            adc_val = self.read_adc(0)  # Current sensor on channel 0
            voltage = (adc_val * self.MCP3008_VREF) / self.MCP3008_MAX
            
            # ACS712-5A: 0A = 2.5V, sensitivity = 185mV/A
            zero_voltage = self.config['CURRENT_ZERO_VOLTAGE']
            sensitivity = self.config['CURRENT_SENSITIVITY']
            
            current = (voltage - zero_voltage) / sensitivity
            return max(0, current)  # Clamp to positive
        except Exception as e:
            logger.error(f"Error reading current: {e}")
            return 0.0
    
    def read_temperature(self):
        """
        Read temperature and humidity from DHT11
        
        Returns:
            Tuple of (temperature_celsius, humidity_percent)
        """
        if self.simulation_mode:
            # Simulate with slight variation
            self.temp_sim += random.uniform(-1, 1)
            self.temp_sim = max(20, min(50, self.temp_sim))
            return self.temp_sim, 65 + random.uniform(-5, 5)
        
        try:
            if not HAS_DHT:
                return 0.0, 0.0
            
            result = self.dht_sensor.read()
            if not result.get('valid', False):
                logger.warning("DHT11 read failed - invalid data")
                return 0.0, 0.0
            
            return result['temp_c'], result['humidity']
        except Exception as e:
            logger.error(f"Error reading DHT11: {e}")
            return 0.0, 0.0
    
    def read_light_intensity(self):
        """
        Read light intensity from LDR (light dependent resistor)
        Connected to MCP3008 channel 1
        
        Returns:
            Light intensity value (0-1023, higher = brighter)
        """
        if self.simulation_mode:
            # Simulate day/night cycle with variation
            hour = (time.time() / 3600) % 24
            if 6 <= hour <= 18:  # Daytime
                base = 750 + 250 * (1 - abs(hour - 12) / 6)
            else:  # Nighttime
                base = 100
            self.ldr_sim = base + random.uniform(-50, 50)
            return int(self.ldr_sim)
        
        try:
            ldr_raw = self.read_adc(1)  # LDR on channel 1
            return ldr_raw
        except Exception as e:
            logger.error(f"Error reading LDR: {e}")
            return 0
    
    def read_all_sensors(self):
        """
        Read all sensors and return as dictionary
        
        Returns:
            Dictionary with all sensor readings
        """
        try:
            voltage = self.read_voltage()
            current = self.read_current()
            temperature, humidity = self.read_temperature()
            light_intensity = self.read_light_intensity()
            
            return {
                'voltage': voltage,
                'current': current,
                'temperature': temperature,
                'humidity': humidity,
                'light_intensity': light_intensity
            }
        except Exception as e:
            logger.error(f"Error reading all sensors: {e}")
            return None
    
    def set_relay(self, state):
        """
        Control relay for pump
        
        Args:
            state: True to turn ON, False to turn OFF
        """
        if self.simulation_mode:
            self.relay_state_sim = state
            logger.info(f"[SIMULATION] Relay {'ON' if state else 'OFF'} - Pump {'activated' if state else 'deactivated'}")
            return
        
        try:
            if not HAS_GPIO:
                logger.warning("GPIO not available - cannot control relay")
                return
            
            GPIO.output(self.RELAY_PIN, GPIO.HIGH if state else GPIO.LOW)
            logger.info(f"Relay set to {'ON' if state else 'OFF'}")
        except Exception as e:
            logger.error(f"Error setting relay: {e}")
    
    def get_relay_state(self):
        """
        Get current relay state
        
        Returns:
            True if relay is ON, False if OFF
        """
        if self.simulation_mode:
            return self.relay_state_sim
        
        try:
            if not HAS_GPIO:
                return False
            
            return GPIO.input(self.RELAY_PIN) == GPIO.HIGH
        except Exception as e:
            logger.error(f"Error reading relay state: {e}")
            return False
    
    def cleanup(self):
        """Clean up GPIO and SPI resources"""
        try:
            if not self.simulation_mode and HAS_GPIO:
                # Turn off relay before cleanup
                GPIO.output(self.RELAY_PIN, GPIO.LOW)
                GPIO.cleanup()
                logger.info("GPIO cleaned up")
            
            if not self.simulation_mode and hasattr(self, 'spi'):
                self.spi.close()
                logger.info("SPI closed")
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")


# Import numpy for simulation - optional
try:
    import numpy as np
except ImportError:
    # Fallback if numpy not available
    import random
    class np:
        @staticmethod
        def random(*args, **kwargs):
            return random
        
        @staticmethod
        def uniform(a, b):
            return random.uniform(a, b)
