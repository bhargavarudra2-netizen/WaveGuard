// ============================================================
// OccupancyCard.tsx — Presence & Calibration Status Card
// Strict rule: Never infer presence from motion!
// ============================================================

import type { OccupancyStatus, SystemInfo } from '../types/dashboard';
import type { PresenceState, SimulationMode } from '../types/api';
import './OccupancyCard.css';

interface OccupancyCardProps {
  status: OccupancyStatus;
  presenceState: PresenceState;
  confidence: number | null;
  lastUpdated: Date;
  system: SystemInfo;
  onForceState: (mode: SimulationMode) => void;
}

const PRESENCE_CONFIG: Record<
  PresenceState,
  { label: string; colorClass: string; icon: string; description: string }
> = {
  PRESENT: {
    label: 'PRESENT',
    colorClass: 'status--occupied',
    icon: '👤',
    description: 'Calibrated presence detection indicates human occupancy',
  },
  ABSENT: {
    label: 'ABSENT',
    colorClass: 'status--empty',
    icon: '○',
    description: 'Calibrated presence baseline indicates vacant zone',
  },
  UNKNOWN: {
    label: 'UNKNOWN / NOT CALIBRATED',
    colorClass: 'status--uncertain',
    icon: '?',
    description: 'Presence cannot be determined without valid calibration thresholds',
  },
};

export default function OccupancyCard({
  status,
  presenceState,
  confidence,
  lastUpdated,
  system,
  onForceState,
}: OccupancyCardProps) {
  const hms = system.latestHms;
  const isHmsMode = system.data_source === 'hardware' || system.data_source === 'replay';
  const dataStale = system.data_stale;

  const effectivePresence: PresenceState = dataStale
    ? 'UNKNOWN'
    : presenceState || (status === 'occupied' ? 'PRESENT' : status === 'empty' ? 'ABSENT' : 'UNKNOWN');

  const cfg = PRESENCE_CONFIG[effectivePresence] || PRESENCE_CONFIG.UNKNOWN;
  const pct = confidence !== null ? Math.round(confidence * 100) : null;

  const timeStr = lastUpdated.toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: true,
  });

  const calibrationWarning = isHmsMode && hms && !hms.train_thresholds_valid;

  return (
    <div className={`wg-card occupancy-card ${cfg.colorClass}`}>
      {dataStale && (
        <div
          role="alert"
          style={{
            background: 'rgba(255, 69, 69, 0.15)',
            border: '1px solid #FF4545',
            borderRadius: '4px',
            padding: '8px 12px',
            marginBottom: '12px',
            color: '#FF6B6B',
            fontSize: '12px',
          }}
        >
          <strong>⚠ STREAM STALE (&gt; 3.0s timeout)</strong>
          <div style={{ fontSize: '11px', opacity: 0.85 }}>
            Presence set to UNKNOWN. Last packet:{' '}
            {system.last_packet_received_at
              ? new Date(system.last_packet_received_at).toLocaleTimeString()
              : 'N/A'}
          </div>
        </div>
      )}

      {calibrationWarning && !dataStale && (
        <div
          role="status"
          style={{
            background: 'rgba(255, 183, 77, 0.12)',
            border: '1px solid #FFB74D',
            borderRadius: '4px',
            padding: '8px 12px',
            marginBottom: '12px',
            color: '#FFB74D',
            fontSize: '12px',
          }}
        >
          <strong>⚠ Presence Calibration Required</strong>
          <div style={{ fontSize: '11px', opacity: 0.9 }}>
            <code>train_thresholds_valid=false</code> (train_status={hms.train_status_name}, samples={hms.train_sample_count}). Motion does not imply presence.
          </div>
        </div>
      )}

      <div className="card-header">
        <span className="card-label">PRESENCE STATUS</span>
        <span
          className={`card-live-dot ${dataStale ? 'card-live-dot--stale' : ''}`}
          title={dataStale ? 'Stale' : 'Active'}
        />
      </div>

      <div className="occupancy-main">
        <div className="occupancy-icon" aria-hidden="true">
          {cfg.icon}
        </div>
        <div className="occupancy-status-text">{cfg.label}</div>
        <div className="occupancy-desc">
          {dataStale
            ? 'Data stream timed out. Result held UNKNOWN.'
            : cfg.description}
        </div>
      </div>

      {/* Only render confidence score when backend actually computes a valid one */}
      <div className="confidence-section">
        <div className="confidence-row">
          <span className="confidence-label">Presence Confidence</span>
          <span className="confidence-pct">
            {pct !== null ? `${pct}%` : 'Unavailable'}
          </span>
        </div>
        <div className="confidence-bar-track">
          <div
            className="confidence-bar-fill"
            style={{ width: pct !== null ? `${pct}%` : '0%', background: pct === null ? '#607282' : undefined }}
            role="progressbar"
            aria-valuenow={pct ?? 0}
            aria-valuemin={0}
            aria-valuemax={100}
          />
        </div>
      </div>

      <div className="occupancy-meta">
        <span className="meta-label">Last Evaluation:</span>
        <span className="meta-value">{timeStr}</span>
      </div>

      {system.data_source === 'simulated' && (
        <div className="manual-controls">
          <span className="controls-label">SIMULATION SCENARIO OVERRIDE</span>
          <div className="controls-buttons">
            <button type="button" className="ctrl-btn ctrl-empty" onClick={() => onForceState('empty')}>
              EMPTY
            </button>
            <button type="button" className="ctrl-btn ctrl-occupied" onClick={() => onForceState('stationary')}>
              STATIONARY
            </button>
            <button type="button" className="ctrl-btn ctrl-occupied" onClick={() => onForceState('movement')}>
              MOVEMENT
            </button>
            <button type="button" className="ctrl-btn ctrl-uncertain" onClick={() => onForceState('cycle')}>
              CYCLE
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
