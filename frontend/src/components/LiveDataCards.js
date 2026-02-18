import React from 'react';
import '../styles/LiveDataCards.css';

function LiveDataCards({ data }) {
  const cards = [
    {
      title: 'Voltage',
      value: data.voltage.toFixed(2),
      unit: 'V',
      icon: '⚡',
      color: '#FF6B6B',
    },
    {
      title: 'Current',
      value: data.current.toFixed(2),
      unit: 'A',
      icon: '🔌',
      color: '#4ECDC4',
    },
    {
      title: 'Power',
      value: data.power.toFixed(2),
      unit: 'W',
      icon: '💡',
      color: '#FFE66D',
    },
    {
      title: 'Temperature',
      value: data.temperature.toFixed(1),
      unit: '°C',
      icon: '🌡️',
      color: '#95E1D3',
    },
    {
      title: 'Light Intensity',
      value: data.light_intensity.toFixed(0),
      unit: 'LUX',
      icon: '☀️',
      color: '#FFA07A',
    },
  ];

  return (
    <div className="live-data-cards">
      {cards.map((card, index) => (
        <div key={index} className="card" style={{ borderTopColor: card.color }}>
          <div className="card-icon">{card.icon}</div>
          <div className="card-content">
            <h3>{card.title}</h3>
            <div className="card-value">
              <span className="value">{card.value}</span>
              <span className="unit">{card.unit}</span>
            </div>
          </div>
        </div>
      ))}
    </div>
  );
}

export default LiveDataCards;
