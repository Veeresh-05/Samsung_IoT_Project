import React, { useState } from 'react';
import '../styles/PumpControl.css';

function PumpControl({ pumpState, thresholds, onThresholdsUpdate }) {
  const [localThresholds, setLocalThresholds] = useState(thresholds);
  const [isEditing, setIsEditing] = useState(false);
  const [loading, setLoading] = useState(false);

  const handleTogglePump = async () => {
    setLoading(true);
    try {
      const response = await fetch('http://localhost:5000/api/pump/toggle', {
        method: 'POST',
      });
      if (!response.ok) throw new Error('Failed to toggle pump');
      // Component will update via parent's polling
    } catch (err) {
      console.error('Error toggling pump:', err);
      alert('Failed to toggle pump');
    } finally {
      setLoading(false);
    }
  };

  const handleThresholdChange = (key, value) => {
    setLocalThresholds({
      ...localThresholds,
      [key]: parseFloat(value),
    });
  };

  const handleSaveThresholds = () => {
    onThresholdsUpdate(localThresholds);
    setIsEditing(false);
  };

  const handleCancel = () => {
    setLocalThresholds(thresholds);
    setIsEditing(false);
  };

  return (
    <div className="pump-control">
      {/* Pump Status */}
      <div className="pump-status-card">
        <div className="pump-indicator">
          <div className={`pump-light ${pumpState ? 'on' : 'off'}`}></div>
          <h3>Pump Status</h3>
        </div>
        <div className="pump-state">
          <p className={`state ${pumpState ? 'active' : 'inactive'}`}>
            {pumpState ? '💧 RUNNING' : '🛑 STOPPED'}
          </p>
        </div>
        <button
          className={`pump-button ${pumpState ? 'stop' : 'start'} ${loading ? 'loading' : ''}`}
          onClick={handleTogglePump}
          disabled={loading}
        >
          {loading ? 'Processing...' : pumpState ? 'Turn OFF' : 'Turn ON'}
        </button>
      </div>

      {/* Threshold Configuration */}
      <div className="threshold-card">
        <div className="threshold-header">
          <h3>Threshold Configuration</h3>
          {!isEditing && (
            <button className="edit-btn" onClick={() => setIsEditing(true)}>
              ✏️ Edit
            </button>
          )}
        </div>

        {!isEditing ? (
          <div className="threshold-display">
            <div className="threshold-item">
              <span className="threshold-label">Current Threshold:</span>
              <span className="threshold-value">{localThresholds.current_threshold} A</span>
            </div>
            <div className="threshold-item">
              <span className="threshold-label">Light Intensity Threshold:</span>
              <span className="threshold-value">{localThresholds.light_intensity_threshold} LUX</span>
            </div>
            <div className="threshold-item">
              <span className="threshold-label">Power Threshold:</span>
              <span className="threshold-value">{localThresholds.power_threshold} W</span>
            </div>
            <div className="threshold-info">
              <p>💡 Pump auto-activates when:</p>
              <ul>
                <li>Light intensity {'>'} {localThresholds.light_intensity_threshold} LUX AND</li>
                <li>Current {'<'} {localThresholds.current_threshold} A</li>
              </ul>
            </div>
          </div>
        ) : (
          <div className="threshold-edit">
            <div className="input-group">
              <label htmlFor="current_threshold">Current Threshold (A):</label>
              <input
                id="current_threshold"
                type="number"
                step="0.1"
                value={localThresholds.current_threshold}
                onChange={(e) => handleThresholdChange('current_threshold', e.target.value)}
              />
            </div>
            <div className="input-group">
              <label htmlFor="light_intensity_threshold">Light Intensity Threshold (LUX):</label>
              <input
                id="light_intensity_threshold"
                type="number"
                step="50"
                value={localThresholds.light_intensity_threshold}
                onChange={(e) => handleThresholdChange('light_intensity_threshold', e.target.value)}
              />
            </div>
            <div className="input-group">
              <label htmlFor="power_threshold">Power Threshold (W):</label>
              <input
                id="power_threshold"
                type="number"
                step="5"
                value={localThresholds.power_threshold}
                onChange={(e) => handleThresholdChange('power_threshold', e.target.value)}
              />
            </div>
            <div className="threshold-actions">
              <button className="save-btn" onClick={handleSaveThresholds}>
                💾 Save
              </button>
              <button className="cancel-btn" onClick={handleCancel}>
                Cancel
              </button>
            </div>
          </div>
        )}
      </div>

      {/* Auto-Control Logic Info */}
      <div className="info-card">
        <h4>🤖 Auto-Control Logic</h4>
        <ul>
          <li>Pump turns ON when light intensity is high and current is below threshold</li>
          <li>Pump turns OFF when power output improves or light intensity drops</li>
          <li>Manual controls override auto-control temporarily</li>
          <li>System automatically resumes auto-control after 2 minutes</li>
        </ul>
      </div>
    </div>
  );
}

export default PumpControl;
