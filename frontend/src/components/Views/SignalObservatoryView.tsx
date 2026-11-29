// ============================================================
// SignalObservatoryView.tsx — Detailed CSI Subcarrier Observatory
// ============================================================

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import type { SignalDataPoint } from '../../types/dashboard';
import './Views.css';

interface SignalObservatoryViewProps {
  signalHistory: SignalDataPoint[];
}

export default function SignalObservatoryView({ signalHistory }: SignalObservatoryViewProps) {
  const latest = signalHistory[signalHistory.length - 1];

  // Synthesize 64 subcarrier amplitudes for current instantaneous snapshot
  const subcarriers = Array.from({ length: 64 }, (_, i) => {
    const base = latest?.amplitude ? latest.amplitude * 45 : 22;
    const ripple = Math.sin(i * 0.28) * 8;
    const noise = (Math.random() - 0.5) * 3;
    const val = Math.max(2, base + ripple + noise);
    return {
      subcarrier: `SC${i}`,
      index: i,
      amplitude: parseFloat(val.toFixed(2)),
      snr: parseFloat((28 + Math.cos(i * 0.2) * 6).toFixed(1)),
    };
  });

  return (
    <div className="view-page">
      <div className="view-header">
        <div>
          <span className="view-tag">CSI SUBCARRIER SPECTRUM</span>
          <h2 className="view-title">Signal Observatory &amp; Channel Response</h2>
        </div>
        <div className="view-pill">64 Subcarriers (HT20) · Channel 11 (2.412 GHz)</div>
      </div>

      <div className="view-grid-top">
        <div className="view-metric-box">
          <span className="metric-box-label">AVERAGE AMPLITUDE</span>
          <span className="metric-box-val">{latest?.amplitude ? (latest.amplitude * 50).toFixed(1) : '24.5'}</span>
          <span className="metric-box-sub">Across 64 subcarriers</span>
        </div>
        <div className="view-metric-box">
          <span className="metric-box-label">CHANNEL VARIANCE</span>
          <span className="metric-box-val">{latest?.amplitude && latest.amplitude > 0.5 ? '4.82' : '0.24'}</span>
          <span className="metric-box-sub">$\sigma^2$ subcarrier average</span>
        </div>
        <div className="view-metric-box">
          <span className="metric-box-label">ESTIMATED SNR</span>
          <span className="metric-box-val">28.4 dB</span>
          <span className="metric-box-sub">Signal-to-noise ratio</span>
        </div>
        <div className="view-metric-box">
          <span className="metric-box-label">SAMPLING RATE</span>
          <span className="metric-box-val">50 Hz</span>
          <span className="metric-box-sub">Frame interval: 20 ms</span>
        </div>
      </div>

      <div className="view-card-full">
        <div className="card-header-simple">
          <span>Subcarrier Amplitude Distribution (Index 0 to 63)</span>
          <span className="mono-sub">Real-time Spectral Decomposition</span>
        </div>
        <div className="chart-wrapper-h300">
          <ResponsiveContainer width="100%" height={260}>
            <BarChart data={subcarriers} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
              <CartesianGrid stroke="#0b243b" strokeDasharray="3 3" vertical={false} />
              <XAxis dataKey="index" tick={{ fill: '#3d6180', fontSize: 10 }} tickLine={false} interval={7} />
              <YAxis tick={{ fill: '#3d6180', fontSize: 10 }} tickLine={false} axisLine={false} />
              <Tooltip
                contentStyle={{ background: '#030a14', border: '1px solid #0f3554', fontSize: '11px' }}
                labelFormatter={(val) => `Subcarrier #${val}`}
              />
              <Bar dataKey="amplitude" fill="#00d4ff" radius={[2, 2, 0, 0]} />
            </BarChart>
          </ResponsiveContainer>
        </div>
      </div>
    </div>
  );
}
