// ============================================================
// CommandCenter.tsx — Primary View of WAVEGUARD Observatory
// Clean, flat, dark aesthetic with no glow or gradients.
// ============================================================

import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import type {
  OccupancyStatus,
  SignalDataPoint,
  DetectionPayload,
} from '../types/dashboard';
import './CommandCenter.css';

interface CommandCenterProps {
  occupancy: OccupancyStatus;
  detection: DetectionPayload;
  signalHistory: SignalDataPoint[];
  isRunning: boolean;
  onForceState: (state: OccupancyStatus) => void;
}

/** Custom clean tooltip */
function WaveformTooltip({
  active,
  payload,
  label,
}: {
  active?: boolean;
  payload?: Array<{ value: number; name: string }>;
  label?: string;
}) {
  if (!active || !payload || payload.length === 0) return null;

  return (
    <div className="telemetry-tooltip">
      <div className="tooltip-time-text">{label}</div>
      <div className="tooltip-val-row">
        <span>Amplitude:</span>
        <span className="tooltip-val">{payload[0].value.toFixed(3)}</span>
      </div>
    </div>
  );
}

export default function CommandCenter({
  occupancy,
  detection,
  signalHistory,
  isRunning,
  onForceState,
}: CommandCenterProps) {
  const latest = signalHistory[signalHistory.length - 1];
  const rssiValue = latest?.strength ? `${latest.strength.toFixed(1)} dBm` : '-50.5 dBm';

  // Subtitle text
  let occupancySub = 'No movement detected';
  if (occupancy === 'EMPTY') {
    occupancySub = 'Room clear · ambient baseline';
  } else if (occupancy === 'OCCUPIED') {
    occupancySub = detection.movement ? 'Movement detected · dynamic' : 'No movement detected · static';
  } else {
    occupancySub = 'Confidence assessing…';
  }

  // ML Prediction format
  const mlState = detection.state || (occupancy === 'EMPTY' ? 'EMPTY' : (detection.movement ? 'OCCUPIED_MOVING' : 'OCCUPIED_STATIONARY'));
  const mlConfidencePct = Math.round(detection.confidence * 100);

  return (
    <div className="command-center-root">
      {/* 1. Observatory Tagline Banner */}
      <section className="observatory-tagline-bar">
        <div className="tagline-left">
          <div className="tagline-breadcrumb">WAVEGUARD / OBSERVATORY 01</div>
          <h2 className="tagline-headline">
            A quiet room leaves a signal. A moving body reshapes it.
          </h2>
        </div>
        <div className="tagline-right">
          <div className="privacy-pill">
            <svg width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
              <path d="M12 22s8-4 8-10V5l-8-3-8 3v7c0 6 8 10 8 10z" />
            </svg>
            <span>Privacy-preserving sensing active</span>
          </div>
        </div>
      </section>

      {/* 2. Four Information Cards in 1 Horizontal Row */}
      <section className="command-cards-grid">
        {/* Card 1: OCCUPANCY STATE */}
        <div className="command-card">
          <div className="card-top-row">
            <span className="command-card-label">Occupancy state</span>
            <div className="override-chips" title="Manual simulation override">
              <button
                type="button"
                className={`chip ${occupancy === 'OCCUPIED' ? 'chip--selected' : ''}`}
                onClick={() => onForceState('OCCUPIED')}
              >
                OCC
              </button>
              <button
                type="button"
                className={`chip ${occupancy === 'EMPTY' ? 'chip--selected' : ''}`}
                onClick={() => onForceState('EMPTY')}
              >
                EMP
              </button>
              <button
                type="button"
                className={`chip ${occupancy === 'UNCERTAIN' ? 'chip--selected' : ''}`}
                onClick={() => onForceState('UNCERTAIN')}
              >
                UNC
              </button>
            </div>
          </div>
          <div className={`command-card-value ${occupancy === 'OCCUPIED' ? 'val-occupied' : 'val-neutral'}`}>
            {occupancy}
          </div>
          <div className="command-card-sub">{occupancySub}</div>
        </div>

        {/* Card 2: SIGNAL SOURCE */}
        <div className="command-card">
          <div className="command-card-label">Signal source</div>
          <div className="command-card-value val-source">
            SIMULATION
          </div>
          <div className="command-card-sub">Deterministic CSI stream</div>
        </div>

        {/* Card 3: RSSI LEVEL */}
        <div className="command-card">
          <div className="command-card-label">RSSI level</div>
          <div className="command-card-value val-rssi">
            {rssiValue}
          </div>
          <div className="command-card-sub">2.4 GHz channel 11</div>
        </div>

        {/* Card 4: ML PREDICTION */}
        <div className="command-card">
          <div className="command-card-label">ML prediction</div>
          <div className="command-card-value val-prediction">
            {mlState}
          </div>
          <div className="command-card-sub">
            Confidence: {mlConfidencePct}% · Random Forest
          </div>
        </div>
      </section>

      {/* 3. Primary Visual Element: CSI Amplitude Waveform */}
      <section className="telemetry-waveform-section">
        <div className="telemetry-header">
          <div className="telemetry-title-block">
            <div className="telemetry-meta">Live telemetry</div>
            <h3 className="telemetry-heading">CSI amplitude waveform</h3>
          </div>
          <div className="telemetry-status-right">
            <span className={`streaming-dot ${isRunning ? 'dot--live' : 'dot--paused'}`} />
            <span className="streaming-text">{isRunning ? 'Streaming' : 'Paused'}</span>
          </div>
        </div>

        {/* Responsive Recharts Chart filling the remaining viewport */}
        <div className="waveform-chart-wrap">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={signalHistory} margin={{ top: 8, right: 12, left: -22, bottom: 0 }}>
              <defs>
                <linearGradient id="csiWaveGradient" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#00E5A0" stopOpacity={0.16} />
                  <stop offset="100%" stopColor="#00E5A0" stopOpacity={0.01} />
                </linearGradient>
              </defs>

              <CartesianGrid stroke="#131E27" strokeDasharray="3 3" vertical={false} />

              <XAxis
                dataKey="time"
                tick={{ fill: '#607282', fontSize: 11, fontFamily: 'ui-monospace, Consolas, monospace' }}
                tickLine={false}
                axisLine={{ stroke: '#131E27' }}
                interval="preserveStartEnd"
              />

              <YAxis
                domain={[0.2, 0.85]}
                ticks={[0.2, 0.4, 0.6, 0.85]}
                tick={{ fill: '#607282', fontSize: 11, fontFamily: 'ui-monospace, Consolas, monospace' }}
                tickLine={false}
                axisLine={false}
              />

              <Tooltip content={<WaveformTooltip />} />

              <Area
                type="monotone"
                dataKey="amplitude"
                stroke="#00E5A0"
                strokeWidth={2}
                fill="url(#csiWaveGradient)"
                dot={false}
                isAnimationActive={false}
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </section>
    </div>
  );
}
