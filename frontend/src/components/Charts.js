import React from 'react';
import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
  ComposedChart,
} from 'recharts';
import '../styles/Charts.css';

function Charts({ data }) {
  // Handle empty data
  if (!data || !data.timestamps || data.timestamps.length === 0) {
    return (
      <div className="charts-container">
        <div className="loading-message">
          <p>Loading historical data...</p>
          <p style={{ fontSize: '14px', color: '#666' }}>Charts will appear as data is collected</p>
        </div>
      </div>
    );
  }

  // Format data for charts
  const chartData = data.timestamps.map((timestamp, index) => ({
    timestamp: typeof timestamp === 'string' ? timestamp : String(timestamp),
    voltage: parseFloat(data.voltages[index]) || 0,
    current: parseFloat(data.currents[index]) || 0,
    power: parseFloat(data.powers[index]) || 0,
    light_intensity: parseFloat(data.light_intensities[index]) || 0,
  }));

  // Show only last 20 data points for clarity
  const displayData = chartData.slice(-20);

  return (
    <div className="charts-container">
      {/* Voltage Chart */}
      <div className="chart-card">
        <h3>Voltage Over Time</h3>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={displayData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="timestamp" tick={{ fontSize: 12 }} angle={-45} textAnchor="end" height={80} />
            <YAxis />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey="voltage" stroke="#FF6B6B" dot={false} name="Voltage (V)" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Current Chart */}
      <div className="chart-card">
        <h3>Current Over Time</h3>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={displayData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="timestamp" tick={{ fontSize: 12 }} angle={-45} textAnchor="end" height={80} />
            <YAxis />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey="current" stroke="#4ECDC4" dot={false} name="Current (A)" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Power Chart */}
      <div className="chart-card">
        <h3>Power Output Over Time</h3>
        <ResponsiveContainer width="100%" height={300}>
          <LineChart data={displayData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="timestamp" tick={{ fontSize: 12 }} angle={-45} textAnchor="end" height={80} />
            <YAxis />
            <Tooltip />
            <Legend />
            <Line type="monotone" dataKey="power" stroke="#FFE66D" dot={false} name="Power (W)" />
          </LineChart>
        </ResponsiveContainer>
      </div>

      {/* Light Intensity vs Power */}
      <div className="chart-card">
        <h3>Light Intensity vs Power</h3>
        <ResponsiveContainer width="100%" height={300}>
          <ComposedChart data={displayData}>
            <CartesianGrid strokeDasharray="3 3" />
            <XAxis dataKey="timestamp" tick={{ fontSize: 12 }} angle={-45} textAnchor="end" height={80} />
            <YAxis yAxisId="left" />
            <YAxis yAxisId="right" orientation="right" />
            <Tooltip />
            <Legend />
            <Line
              yAxisId="left"
              type="monotone"
              dataKey="light_intensity"
              stroke="#FFA07A"
              dot={false}
              name="Light Intensity (LUX)"
            />
            <Line
              yAxisId="right"
              type="monotone"
              dataKey="power"
              stroke="#FFE66D"
              dot={false}
              name="Power (W)"
            />
          </ComposedChart>
        </ResponsiveContainer>
      </div>
    </div>
  );
}

export default Charts;
