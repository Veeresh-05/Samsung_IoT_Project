import React, { useState, useEffect } from 'react';
import LiveDataCards from './LiveDataCards';
import Charts from './Charts';
import PumpControl from './PumpControl';
import '../styles/Dashboard.css';

function Dashboard() {
  const [sensorData, setSensorData] = useState({
    voltage: 0,
    current: 0,
    power: 0,
    temperature: 0,
    light_intensity: 0,
  });

  const [systemStatus, setSystemStatus] = useState({
    pump_state: false,
    alert_state: false,
  });

  const [historicalData, setHistoricalData] = useState({
    timestamps: [],
    voltages: [],
    currents: [],
    powers: [],
    light_intensities: [],
  });

  const [thresholds, setThresholds] = useState({
    current_threshold: 0.2,
    light_intensity_threshold: 300,
    power_threshold: 50,
  });

  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const API_URL = 'http://localhost:5000/api';

  // Fetch real-time sensor data
  useEffect(() => {
    const fetchSensorData = async () => {
      try {
        const response = await fetch(`${API_URL}/sensor-data`);
        if (!response.ok) throw new Error('Failed to fetch sensor data');
        const data = await response.json();
        setSensorData(data);
        setLoading(false);
      } catch (err) {
        console.error('Error fetching sensor data:', err);
        setError(err.message);
      }
    };

    // Fetch immediately and then every 5 seconds
    fetchSensorData();
    const sensorInterval = setInterval(fetchSensorData, 5000);

    return () => clearInterval(sensorInterval);
  }, []);

  // Fetch system status
  useEffect(() => {
    const fetchSystemStatus = async () => {
      try {
        const response = await fetch(`${API_URL}/system-status`);
        if (!response.ok) throw new Error('Failed to fetch system status');
        const data = await response.json();
        setSystemStatus(data);
      } catch (err) {
        console.error('Error fetching system status:', err);
      }
    };

    fetchSystemStatus();
    const statusInterval = setInterval(fetchSystemStatus, 5000);

    return () => clearInterval(statusInterval);
  }, []);

  // Fetch historical data
  useEffect(() => {
    const fetchHistoricalData = async () => {
      try {
        const response = await fetch(`${API_URL}/historical-data?limit=50`);
        if (!response.ok) throw new Error('Failed to fetch historical data');
        const data = await response.json();
        
        const timestamps = data.map(d => new Date(d.timestamp).toLocaleTimeString());
        const voltages = data.map(d => d.voltage);
        const currents = data.map(d => d.current);
        const powers = data.map(d => d.power);
        const light_intensities = data.map(d => d.light_intensity);

        setHistoricalData({
          timestamps,
          voltages,
          currents,
          powers,
          light_intensities,
        });
      } catch (err) {
        console.error('Error fetching historical data:', err);
      }
    };

    fetchHistoricalData();
    const historyInterval = setInterval(fetchHistoricalData, 30000);

    return () => clearInterval(historyInterval);
  }, []);

  // Fetch thresholds
  useEffect(() => {
    const fetchThresholds = async () => {
      try {
        const response = await fetch(`${API_URL}/thresholds`);
        if (!response.ok) throw new Error('Failed to fetch thresholds');
        const data = await response.json();
        setThresholds(data);
      } catch (err) {
        console.error('Error fetching thresholds:', err);
      }
    };

    fetchThresholds();
  }, []);

  const handleUpdateThresholds = async (newThresholds) => {
    try {
      const response = await fetch(`${API_URL}/thresholds`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(newThresholds),
      });
      if (!response.ok) throw new Error('Failed to update thresholds');
      const data = await response.json();
      setThresholds(data);
      alert('Thresholds updated successfully!');
    } catch (err) {
      console.error('Error updating thresholds:', err);
      alert('Failed to update thresholds');
    }
  };

  if (loading) {
    return <div className="dashboard loading">Loading...</div>;
  }

  if (error) {
    return <div className="dashboard error">Error: {error}</div>;
  }

  return (
    <div className="dashboard">
      <header className="dashboard-header">
        <h1>☀️ Solar Plant Monitoring Dashboard</h1>
        <div className={`status-indicator ${systemStatus.alert_state ? 'alert' : 'normal'}`}>
          {systemStatus.alert_state ? '⚠️ Alert' : '✅ Normal'}
        </div>
      </header>

      <div className="dashboard-container">
        {/* Live Data Cards */}
        <section className="section">
          <h2>Real-Time Sensor Data</h2>
          <LiveDataCards data={sensorData} />
        </section>

        {/* Charts */}
        <section className="section">
          <h2>Performance Metrics</h2>
          <Charts data={historicalData} />
        </section>

        {/* Pump Control */}
        <section className="section">
          <h2>Pump Control</h2>
          <PumpControl
            pumpState={systemStatus.pump_state}
            thresholds={thresholds}
            onThresholdsUpdate={handleUpdateThresholds}
          />
        </section>
      </div>

      <footer className="dashboard-footer">
        <p>Solar Panel Monitoring System | Raspberry Pi 4B | Last Update: {new Date().toLocaleTimeString()}</p>
      </footer>
    </div>
  );
}

export default Dashboard;
