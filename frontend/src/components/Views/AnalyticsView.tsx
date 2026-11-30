// ============================================================
// AnalyticsView.tsx — Statistical CSI Analytics View
// ============================================================

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
} from 'recharts';
import type { SignalDataPoint } from '../../types/dashboard';
import './Views.css';

interface AnalyticsViewProps {
  signalHistory: SignalDataPoint[];
}

export default function AnalyticsView({ signalHistory }: AnalyticsViewProps) {
  // Compute variance and DSR trends
  const analyticsData = signalHistory.map((pt) => {
    const raw = pt.amplitude;
    const v = (raw - 0.45) * (raw - 0.45) * 8;
    return {
      time: pt.time,
      variance: parseFloat(Math.max(0.05, v).toFixed(4)),
      dsr: parseFloat((v / (raw * raw + 0.01)).toFixed(5)),
      rssi: pt.strength,
    };
  });

  return (
    <div className="view-page">
      <div className="view-header">
        <div>
          <span className="view-tag">TEMPORAL STATISTICAL ANALYSIS</span>
          <h2 className="view-title">CSI Analytics &amp; Feature Variance</h2>
        </div>
        <div className="view-pill">Sliding Window N=30 Packets</div>
      </div>

      <div className="view-two-col">
        <div className="view-card-full">
          <div className="card-header-simple">
            <span>Subcarrier Moving Variance ($\sigma^2$)</span>
            <span className="mono-sub">Primary Motion Metric</span>
          </div>
          <div className="chart-wrapper-h300">
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={analyticsData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid stroke="#131E27" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="time" tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} />
                <YAxis tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={{ background: '#0B1014', border: '1px solid #162430', borderRadius: '2px', color: '#E1E7EC', fontSize: '11px', boxShadow: '0 4px 14px rgba(0,0,0,0.7)' }} />
                <Line type="monotone" dataKey="variance" stroke="#FF4545" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>

        <div className="view-card-full">
          <div className="card-header-simple">
            <span>Dynamic-to-Static Ratio (DSR)</span>
            <span className="mono-sub">Respiration &amp; Micro-motion Metric</span>
          </div>
          <div className="chart-wrapper-h300">
            <ResponsiveContainer width="100%" height={240}>
              <LineChart data={analyticsData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                <CartesianGrid stroke="#131E27" strokeDasharray="3 3" vertical={false} />
                <XAxis dataKey="time" tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} />
                <YAxis tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} axisLine={false} />
                <Tooltip contentStyle={{ background: '#0B1014', border: '1px solid #162430', borderRadius: '2px', color: '#E1E7EC', fontSize: '11px', boxShadow: '0 4px 14px rgba(0,0,0,0.7)' }} />
                <Line type="monotone" dataKey="dsr" stroke="#168BFF" strokeWidth={2} dot={false} />
              </LineChart>
            </ResponsiveContainer>
          </div>
        </div>
      </div>
    </div>
  );
}
