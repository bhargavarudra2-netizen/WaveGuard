// ============================================================
// SignalMonitor.tsx — WiFi CSI Waveform Chart (Recharts)
// ============================================================
// All data displayed here is SIMULATED.
// This component shows how real CSI data might look.
// ============================================================

import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from 'recharts';
import type { SignalDataPoint } from '../types/dashboard';
import './SignalMonitor.css';

interface SignalMonitorProps {
  data: SignalDataPoint[];
  isRunning: boolean;
}

/** Custom tooltip that appears when hovering over the chart */
function CustomTooltip({
  active,
  payload,
  label,
}: {
  active?: boolean;
  payload?: Array<{ value: number; name: string; color: string }>;
  label?: string;
}) {
  if (!active || !payload || payload.length === 0) return null;

  return (
    <div className="chart-tooltip">
      <p className="tooltip-time">{label}</p>
      {payload.map((p) => (
        <p key={p.name} className="tooltip-row" style={{ color: '#E4E7EB' }}>
          <span>{p.name}:</span>
          <span>{p.value.toFixed(2)}</span>
        </p>
      ))}
    </div>
  );
}

export default function SignalMonitor({ data, isRunning }: SignalMonitorProps) {
  // Calculate stats from the latest data
  const latest = data[data.length - 1];
  const amplitudes = data.map((d) => d.amplitude);
  const avgAmplitude =
    amplitudes.length > 0
      ? amplitudes.reduce((a, b) => a + b, 0) / amplitudes.length
      : 0;
  const variation =
    amplitudes.length > 1
      ? Math.max(...amplitudes) - Math.min(...amplitudes)
      : 0;

  return (
    <div className="wg-card signal-card">
      {/* Card header */}
      <div className="card-header">
        <span className="card-label">WIFI CSI SIGNAL MONITOR</span>
        <div className="signal-header-right">
          <span className="sim-label">⚠ SIMULATED CSI DATA</span>
          {isRunning && <span className="live-badge">● LIVE</span>}
        </div>
      </div>

      {/* Stats row */}
      <div className="signal-stats">
        <div className="stat-item">
          <span className="stat-label">Amplitude</span>
          <span className="stat-value">{latest?.amplitude.toFixed(1) ?? '--'}</span>
        </div>
        <div className="stat-item">
          <span className="stat-label">Signal Strength</span>
          <span className="stat-value">{latest?.strength.toFixed(1) ?? '--'} dBm</span>
        </div>
        <div className="stat-item">
          <span className="stat-label">Avg Amplitude</span>
          <span className="stat-value">{avgAmplitude.toFixed(1)}</span>
        </div>
        <div className="stat-item">
          <span className="stat-label">Variation</span>
          <span className="stat-value">{variation.toFixed(1)}</span>
        </div>
      </div>

      {/* Recharts waveform */}
      <div className="chart-container">
        <ResponsiveContainer width="100%" height={200}>
          <AreaChart data={data} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
            <defs>
              {/* Gradient fill for the area under the waveform */}
              <linearGradient id="csiGradient" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0%" stopColor="#00E5A0" stopOpacity={0.16} />
                <stop offset="100%" stopColor="#00E5A0" stopOpacity={0.01} />
              </linearGradient>
            </defs>

            <CartesianGrid stroke="#131E27" strokeDasharray="3 3" vertical={false} />

            {/* Reference line showing the average */}
            <ReferenceLine
              y={avgAmplitude}
              stroke="#168BFF"
              strokeDasharray="4 4"
              label={{ value: 'avg', fill: '#168BFF', fontSize: 10, fontFamily: 'monospace' }}
            />

            <XAxis
              dataKey="time"
              tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }}
              tickLine={false}
              axisLine={{ stroke: '#131E27' }}
              interval="preserveStartEnd"
            />
            <YAxis
              tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }}
              tickLine={false}
              axisLine={false}
              domain={[0, 100]}
            />
            <Tooltip content={<CustomTooltip />} />

            {/* The main CSI amplitude waveform */}
            <Area
              type="monotone"
              dataKey="amplitude"
              name="CSI Amplitude"
              stroke="#00E5A0"
              strokeWidth={1.8}
              fill="url(#csiGradient)"
              dot={false}
              isAnimationActive={false} // disabled for smooth live updates
            />
          </AreaChart>
        </ResponsiveContainer>
      </div>

      {/* Footer note */}
      <p className="signal-disclaimer">
        This waveform displays simulated CSI amplitude data. In a live deployment, real ESP32
        measurements would appear here via WebSocket.
      </p>
    </div>
  );
}
