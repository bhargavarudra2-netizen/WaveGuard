// ============================================================
// DetectionPanel.tsx — Human Presence & Movement Detection
// ============================================================
// All detection values are SIMULATED. No actual human
// detection algorithm is running in this demo.
// ============================================================

import type { DetectionPayload } from '../types/dashboard';
import './DetectionPanel.css';

interface DetectionPanelProps {
  detection: DetectionPayload;
}

export default function DetectionPanel({ detection }: DetectionPanelProps) {
  const { presence, movement, confidence } = detection;
  const pct = Math.round(confidence * 100);

  // Determine overall detection status text
  let statusText: string;
  let statusClass: string;
  if (presence && movement) {
    statusText = 'ACTIVE — Human with movement';
    statusClass = 'det-status--active';
  } else if (presence) {
    statusText = 'STATIC — Human present, no movement';
    statusClass = 'det-status--static';
  } else {
    statusText = 'CLEAR — No human detected';
    statusClass = 'det-status--clear';
  }

  return (
    <div className="wg-card detection-card">
      {/* Header */}
      <div className="card-header">
        <span className="card-label">HUMAN PRESENCE DETECTION</span>
        <span className="det-mode-badge">SIMULATED</span>
      </div>

      {/* Detection grid: 4 key metrics */}
      <div className="detection-grid">

        {/* Human Presence */}
        <div className={`det-metric ${presence ? 'det-metric--yes' : 'det-metric--no'}`}>
          <div className="det-metric-icon">
            {presence ? '👤' : '○'}
          </div>
          <div className="det-metric-label">Human Presence</div>
          <div className="det-metric-value">
            {presence ? 'YES' : 'NO'}
          </div>
        </div>

        {/* Movement */}
        <div className={`det-metric ${movement ? 'det-metric--movement' : 'det-metric--still'}`}>
          <div className="det-metric-icon">
            {movement ? '〜' : '—'}
          </div>
          <div className="det-metric-label">Movement</div>
          <div className="det-metric-value">
            {movement ? 'DETECTED' : 'NOT DETECTED'}
          </div>
        </div>

        {/* Confidence */}
        <div className="det-metric det-metric--confidence">
          <div className="det-metric-icon">◎</div>
          <div className="det-metric-label">Confidence</div>
          <div className="det-metric-value det-confidence-value">{pct}%</div>
        </div>

        {/* Signal value */}
        <div className="det-metric det-metric--signal">
          <div className="det-metric-icon">▲</div>
          <div className="det-metric-label">Signal Value</div>
          <div className="det-metric-value">{detection.signal.toFixed(1)}</div>
        </div>
      </div>

      {/* Confidence ring / bar */}
      <div className="det-confidence-bar-wrap">
        <div className="det-confidence-label-row">
          <span>Detection Confidence</span>
          <span className="det-confidence-pct">{pct}%</span>
        </div>
        <div className="det-confidence-track">
          <div
            className="det-confidence-fill"
            style={{ width: `${pct}%`, '--conf-color': pct >= 70 ? '#00d4ff' : pct >= 50 ? '#ffbe32' : '#ff5050' } as React.CSSProperties}
          />
        </div>
      </div>

      {/* Status line */}
      <div className={`det-status-line ${statusClass}`}>
        <span className="det-status-dot" />
        <span>{statusText}</span>
      </div>

      {/* Disclaimer */}
      <p className="det-disclaimer">
        ⚠ All detection results are simulated. No machine learning or actual WiFi CSI
        processing is active in this demo.
      </p>
    </div>
  );
}
