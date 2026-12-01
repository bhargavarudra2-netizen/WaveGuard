// ============================================================
// SignalMonitor.tsx — Live Signal Metrics Chart (HMS or Simulated CSI)
// ============================================================

import {
  LineChart,
  Line,
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import type { SignalDataPoint, SystemInfo } from '../types/dashboard';
import './SignalMonitor.css';

interface SignalMonitorProps {
  data: SignalDataPoint[];
  system: SystemInfo;
  isRunning: boolean;
}

export default function SignalMonitor({ data, system, isRunning }: SignalMonitorProps) {
  const latest = data[data.length - 1];
  const hms = system.latestHms;
  const isHms = system.data_source === 'hardware' || system.data_source === 'replay';

  const sourceTag =
    system.data_source === 'hardware'
      ? 'HARDWARE / LIVE'
      : system.data_source === 'replay'
      ? 'REPLAY'
      : 'SIMULATED';

  return (
    <div className="wg-card signal-card">
      <div className="card-header">
        <span className="card-label">
          {isHms ? 'ESP32-S3 HMS SIGNAL TELEMETRY' : 'SIMULATED CSI SIGNAL MONITOR'}
        </span>
        <div className="signal-header-right">
          <span className="sim-label">{sourceTag}</span>
          {isRunning && !system.data_stale && <span className="live-badge">● STREAMING</span>}
        </div>
      </div>

      {isHms && hms ? (
        <div className="signal-stats">
          <div className="stat-item">
            <span className="stat-label">Jitter</span>
            <span className="stat-value">{hms.jitter_value.toFixed(5)}</span>
          </div>
          <div className="stat-item">
            <span className="stat-label">Wander</span>
            <span className="stat-value">{hms.wander_value.toFixed(5)}</span>
          </div>
          <div className="stat-item">
            <span className="stat-label">Smooth Scaled</span>
            <span className="stat-value">{hms.smooth_scaled.toLocaleString()}</span>
          </div>
          <div className="stat-item">
            <span className="stat-label">Packet Rate</span>
            <span className="stat-value">{latest ? `${latest.packetRate.toFixed(1)} Hz` : '--'}</span>
          </div>
        </div>
      ) : (
        <div className="signal-stats">
          <div className="stat-item">
            <span className="stat-label">Mean Amplitude</span>
            <span className="stat-value">{latest?.amplitude !== null && latest?.amplitude !== undefined ? latest.amplitude.toFixed(2) : '--'}</span>
          </div>
          <div className="stat-item">
            <span className="stat-label">RSSI (dBm)</span>
            <span className="stat-value">{latest?.strength !== null && latest?.strength !== undefined ? `${latest.strength.toFixed(1)} dBm` : '--'}</span>
          </div>
          <div className="stat-item">
            <span className="stat-label">Variance</span>
            <span className="stat-value">{latest?.variance !== null && latest?.variance !== undefined ? latest.variance.toFixed(3) : '--'}</span>
          </div>
          <div className="stat-item">
            <span className="stat-label">Packet Rate</span>
            <span className="stat-value">{latest ? `${latest.packetRate.toFixed(1)} Hz` : '--'}</span>
          </div>
        </div>
      )}

      <div className="chart-container">
        <ResponsiveContainer width="100%" height={200}>
          {isHms ? (
            <LineChart data={data.filter((d) => d.jitterValue !== null)} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
              <CartesianGrid stroke="#131E27" strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="time" tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} />
              <YAxis yAxisId="left" tick={{ fill: '#00E5A0', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} axisLine={false} />
              <YAxis yAxisId="right" orientation="right" tick={{ fill: '#168BFF', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} axisLine={false} />
              <Tooltip contentStyle={{ background: '#0B1014', border: '1px solid #162430', borderRadius: '2px', color: '#E1E7EC', fontSize: '11px' }} />
              <Line yAxisId="left" type="monotone" dataKey="jitterValue" name="Jitter" stroke="#00E5A0" strokeWidth={1.8} dot={false} isAnimationActive={false} />
              <Line yAxisId="left" type="monotone" dataKey="wanderValue" name="Wander" stroke="#FFB74D" strokeWidth={1.5} dot={false} isAnimationActive={false} />
              <Line yAxisId="right" type="monotone" dataKey="smoothScaled" name="Smooth Scaled" stroke="#168BFF" strokeWidth={1.4} dot={false} isAnimationActive={false} />
            </LineChart>
          ) : (
            <AreaChart data={data.filter((d) => d.amplitude !== null)} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
              <CartesianGrid stroke="#131E27" strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="time" tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} />
              <YAxis tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} axisLine={false} />
              <Tooltip contentStyle={{ background: '#0B1014', border: '1px solid #162430', borderRadius: '2px', color: '#E1E7EC', fontSize: '11px' }} />
              <Area type="monotone" dataKey="amplitude" name="Mean CSI Amplitude" stroke="#00E5A0" strokeWidth={1.8} fillOpacity={0.12} fill="#00E5A0" dot={false} isAnimationActive={false} />
            </AreaChart>
          )}
        </ResponsiveContainer>
      </div>
    </div>
  );
}
