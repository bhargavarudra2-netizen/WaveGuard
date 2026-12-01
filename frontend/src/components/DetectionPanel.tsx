// ============================================================
// DetectionPanel.tsx — Motion & Firmware Diagnostics Panel
// ============================================================

import type { DetectionPayload, SystemInfo } from '../types/dashboard';
import './DetectionPanel.css';

interface DetectionPanelProps {
  detection: DetectionPayload;
  system: SystemInfo;
}

export default function DetectionPanel({ detection, system }: DetectionPanelProps) {
  const { motion_state, presence_state, details, data_source } = detection;
  const hms = system.latestHms;
  const isStale = system.data_stale || details?.reason === 'stale_data_timeout';
  const effectiveMotion = isStale ? 'UNKNOWN' : motion_state;
  const effectivePresence = isStale ? 'UNKNOWN' : presence_state;

  const badgeText =
    data_source === 'hardware'
      ? 'HARDWARE / LIVE'
      : data_source === 'replay'
      ? 'REPLAY'
      : 'SIMULATED';

  let statusText: string;
  let statusClass: string;

  if (isStale) {
    statusText = 'TIMEOUT — Stream silent (>3.0s). Safe state: UNKNOWN';
    statusClass = 'det-status--clear';
  } else if (effectiveMotion === 'ACTIVE') {
    statusText = 'MOTION ACTIVE — Dynamic channel perturbation detected';
    statusClass = 'det-status--active';
  } else if (effectiveMotion === 'INACTIVE') {
    statusText = 'MOTION INACTIVE — No active motion detected';
    statusClass = 'det-status--clear';
  } else {
    statusText = 'MOTION UNKNOWN — Waiting for telemetry';
    statusClass = 'det-status--clear';
  }

  return (
    <div className="wg-card detection-card">
      <div className="card-header">
        <span className="card-label">MOTION &amp; PRESENCE TELEMETRY</span>
        <span className={`det-mode-badge ${data_source === 'hardware' ? 'det-mode-badge--live' : ''}`}>
          {badgeText}
        </span>
      </div>

      <div className="detection-grid">
        <div
          className={`det-metric ${
            effectiveMotion === 'ACTIVE' ? 'det-metric--movement' : 'det-metric--still'
          }`}
        >
          <div className="det-metric-icon">{effectiveMotion === 'ACTIVE' ? '〜' : effectiveMotion === 'INACTIVE' ? '—' : '?'}</div>
          <div className="det-metric-label">Motion Status</div>
          <div className="det-metric-value">{effectiveMotion}</div>
        </div>

        <div
          className={`det-metric ${
            effectivePresence === 'PRESENT'
              ? 'det-metric--yes'
              : effectivePresence === 'ABSENT'
              ? 'det-metric--no'
              : 'det-metric--still'
          }`}
        >
          <div className="det-metric-icon">{effectivePresence === 'PRESENT' ? '👤' : effectivePresence === 'ABSENT' ? '○' : '?'}</div>
          <div className="det-metric-label">Presence Status</div>
          <div className="det-metric-value">{effectivePresence}</div>
        </div>

        <div className="det-metric det-metric--confidence">
          <div className="det-metric-icon">Δ</div>
          <div className="det-metric-label">{hms ? 'Jitter Value' : 'Smoothed Var'}</div>
          <div className="det-metric-value">
            {hms ? hms.jitter_value.toFixed(4) : detection.variance !== null ? detection.variance.toFixed(3) : '--'}
          </div>
        </div>

        <div className="det-metric det-metric--signal">
          <div className="det-metric-icon">≈</div>
          <div className="det-metric-label">{hms ? 'Smooth Scaled' : 'Signal RSSI'}</div>
          <div className="det-metric-value">
            {hms ? hms.smooth_scaled.toLocaleString() : detection.signal !== null ? `${detection.signal} dBm` : '--'}
          </div>
        </div>
      </div>

      {hms && (
        <div style={{
          display: 'grid',
          gridTemplateColumns: 'repeat(3, 1fr)',
          gap: '8px',
          marginTop: '10px',
          padding: '8px',
          background: '#0B1014',
          border: '1px solid var(--border)',
          fontSize: '11px',
          fontFamily: 'var(--font-mono)',
        }}>
          <div>Wander: {hms.wander_value.toFixed(4)}</div>
          <div>Enter: {hms.enter_level_scaled.toLocaleString()}</div>
          <div>Exit: {hms.exit_level_scaled.toLocaleString()}</div>
          <div>Init: {hms.init_stage_name}</div>
          <div>Train: {hms.train_status_name} ({hms.train_sample_count})</div>
          <div>Valid: {hms.train_thresholds_valid ? 'TRUE' : 'FALSE'}</div>
        </div>
      )}

      <div className={`det-status-line ${statusClass}`} style={{ marginTop: '12px' }}>
        <span className="det-status-dot" />
        <span>{statusText}</span>
      </div>

      {details?.reason && (
        <div style={{ marginTop: '8px', fontSize: '11px', color: '#607282', fontFamily: 'monospace' }}>
          Reason: {details.reason}
        </div>
      )}
    </div>
  );
}
