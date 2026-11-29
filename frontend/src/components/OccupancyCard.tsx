// ============================================================
// OccupancyCard.tsx — Room Occupancy Status display
// ============================================================

import type { OccupancyStatus } from '../types/dashboard';
import './OccupancyCard.css';

interface OccupancyCardProps {
  status: OccupancyStatus;
  confidence: number;      // 0.0 – 1.0
  lastUpdated: Date;
  onForceState: (state: OccupancyStatus) => void;
}

/** Map each status to display configuration */
const STATUS_CONFIG: Record<
  OccupancyStatus,
  { label: string; color: string; colorClass: string; icon: string; description: string }
> = {
  OCCUPIED: {
    label: 'OCCUPIED',
    color: '#00d4ff',
    colorClass: 'status--occupied',
    icon: '👤',
    description: 'Human presence detected in monitored space',
  },
  EMPTY: {
    label: 'EMPTY',
    color: '#00d464',
    colorClass: 'status--empty',
    icon: '○',
    description: 'No human presence detected',
  },
  UNCERTAIN: {
    label: 'UNCERTAIN',
    color: '#ffbe32',
    colorClass: 'status--uncertain',
    icon: '?',
    description: 'Detection confidence is low — assessing…',
  },
};

export default function OccupancyCard({
  status,
  confidence,
  lastUpdated,
  onForceState,
}: OccupancyCardProps) {
  const cfg = STATUS_CONFIG[status];
  const pct = Math.round(confidence * 100);

  const timeStr = lastUpdated.toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: true,
  });

  return (
    <div className={`wg-card occupancy-card ${cfg.colorClass}`}>
      {/* Card header */}
      <div className="card-header">
        <span className="card-label">ROOM OCCUPANCY STATUS</span>
        <span className="card-live-dot" title="Live (simulated)" />
      </div>

      {/* Main status display */}
      <div className="occupancy-main">
        <div className="occupancy-icon" aria-hidden="true">
          {cfg.icon}
        </div>
        <div className="occupancy-status-text">{cfg.label}</div>
        <div className="occupancy-desc">{cfg.description}</div>
      </div>

      {/* Confidence meter */}
      <div className="confidence-section">
        <div className="confidence-row">
          <span className="confidence-label">Detection Confidence</span>
          <span className="confidence-pct">{pct}%</span>
        </div>
        <div className="confidence-bar-track">
          <div
            className="confidence-bar-fill"
            style={{ width: `${pct}%` }}
            role="progressbar"
            aria-valuenow={pct}
            aria-valuemin={0}
            aria-valuemax={100}
          />
        </div>
      </div>

      {/* Last updated */}
      <div className="occupancy-meta">
        <span className="meta-label">Last Updated:</span>
        <span className="meta-value">{timeStr}</span>
      </div>

      {/* Manual simulation controls */}
      <div className="manual-controls">
        <span className="controls-label">MANUAL OVERRIDE — SIMULATION</span>
        <div className="controls-buttons">
          <button
            className={`ctrl-btn ctrl-occupied ${status === 'OCCUPIED' ? 'ctrl-active' : ''}`}
            onClick={() => onForceState('OCCUPIED')}
          >
            OCCUPIED
          </button>
          <button
            className={`ctrl-btn ctrl-empty ${status === 'EMPTY' ? 'ctrl-active' : ''}`}
            onClick={() => onForceState('EMPTY')}
          >
            EMPTY
          </button>
          <button
            className={`ctrl-btn ctrl-uncertain ${status === 'UNCERTAIN' ? 'ctrl-active' : ''}`}
            onClick={() => onForceState('UNCERTAIN')}
          >
            UNCERTAIN
          </button>
        </div>
      </div>
    </div>
  );
}
