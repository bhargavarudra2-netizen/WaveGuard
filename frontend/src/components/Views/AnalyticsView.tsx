// ============================================================
// AnalyticsView.tsx — Statistical Signal Analytics View
// Uses actual HMS scaled thresholds / jitter or simulated CSI stats
// ============================================================

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import type { SignalDataPoint, SystemInfo } from '../../types/dashboard';
import './Views.css';

interface AnalyticsViewProps {
  signalHistory: SignalDataPoint[];
  system: SystemInfo;
}

export default function AnalyticsView({ signalHistory, system }: AnalyticsViewProps) {
  const isHms = system.data_source === 'hardware' || system.data_source === 'replay';
  const sourceBadge =
    system.data_source === 'hardware'
      ? 'HARDWARE / LIVE'
      : system.data_source === 'replay'
      ? 'REPLAY'
      : '⚠ SIMULATED';

  const hmsSeries = signalHistory
    .filter((pt) => pt.smoothScaled !== null)
    .map((pt) => ({
      time: pt.time,
      smoothScaled: pt.smoothScaled ?? 0,
      enterLevel: pt.enterLevelScaled ?? 0,
      exitLevel: pt.exitLevelScaled ?? 0,
      jitter: Number((pt.jitterValue ?? 0).toFixed(5)),
    }));

  const simSeries = signalHistory
    .filter((pt) => pt.variance !== null)
    .map((pt) => ({
      time: pt.time,
      variance: Number((pt.variance ?? 0).toFixed(4)),
      dsr: Number((pt.dynamicRatio ?? 0).toFixed(5)),
    }));

  return (
    <div className="view-page">
      <div className="view-header">
        <div>
          <span className="view-tag">TEMPORAL STATISTICAL ANALYSIS</span>
          <h2 className="view-title">
            {isHms ? 'HMS Smooth Envelope & Threshold Tracking' : 'CSI Analytics & Feature Variance'}
          </h2>
        </div>
        <div className="view-pill">{sourceBadge}</div>
      </div>

      {isHms ? (
        <div className="view-two-col">
          <div className="view-card-full">
            <div className="card-header-simple">
              <span>Smooth Scaled vs Entry/Exit Levels</span>
              <span className="mono-sub">Firmware Motion Thresholds</span>
            </div>
            <div className="chart-wrapper-h300">
              <ResponsiveContainer width="100%" height={240}>
                <LineChart data={hmsSeries} margin={{ top: 10, right: 10, left: 0, bottom: 0 }}>
                  <CartesianGrid stroke="#131E27" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="time" tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} />
                  <YAxis tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} axisLine={false} />
                  <Tooltip contentStyle={{ background: '#0B1014', border: '1px solid #162430', borderRadius: '2px', color: '#E1E7EC', fontSize: '11px' }} />
                  <Legend wrapperStyle={{ fontSize: '11px', fontFamily: 'monospace' }} />
                  <Line type="monotone" dataKey="smoothScaled" name="Smooth Scaled" stroke="#168BFF" strokeWidth={2} dot={false} isAnimationActive={false} />
                  <Line type="monotone" dataKey="enterLevel" name="Enter Threshold" stroke="#00E5A0" strokeDasharray="4 3" strokeWidth={1.5} dot={false} isAnimationActive={false} />
                  <Line type="monotone" dataKey="exitLevel" name="Exit Threshold" stroke="#FFB74D" strokeDasharray="4 3" strokeWidth={1.5} dot={false} isAnimationActive={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="view-card-full">
            <div className="card-header-simple">
              <span>Jitter Trajectory</span>
              <span className="mono-sub">Instantaneous Motion Delta</span>
            </div>
            <div className="chart-wrapper-h300">
              <ResponsiveContainer width="100%" height={240}>
                <LineChart data={hmsSeries} margin={{ top: 10, right: 10, left: -10, bottom: 0 }}>
                  <CartesianGrid stroke="#131E27" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="time" tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} />
                  <YAxis tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} axisLine={false} />
                  <Tooltip contentStyle={{ background: '#0B1014', border: '1px solid #162430', borderRadius: '2px', color: '#E1E7EC', fontSize: '11px' }} />
                  <Line type="monotone" dataKey="jitter" name="Jitter Value" stroke="#00E5A0" strokeWidth={2} dot={false} isAnimationActive={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      ) : (
        <div className="view-two-col">
          <div className="view-card-full">
            <div className="card-header-simple">
              <span>Subcarrier Moving Variance (σ²)</span>
              <span className="mono-sub">Simulated Motion Metric</span>
            </div>
            <div className="chart-wrapper-h300">
              <ResponsiveContainer width="100%" height={240}>
                <LineChart data={simSeries} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid stroke="#131E27" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="time" tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} />
                  <YAxis tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} axisLine={false} />
                  <Tooltip contentStyle={{ background: '#0B1014', border: '1px solid #162430', borderRadius: '2px', color: '#E1E7EC', fontSize: '11px' }} />
                  <Line type="monotone" dataKey="variance" stroke="#FF4545" strokeWidth={2} dot={false} isAnimationActive={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="view-card-full">
            <div className="card-header-simple">
              <span>Dynamic-to-Static Ratio (DSR)</span>
              <span className="mono-sub">Simulated Micro-motion Metric</span>
            </div>
            <div className="chart-wrapper-h300">
              <ResponsiveContainer width="100%" height={240}>
                <LineChart data={simSeries} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid stroke="#131E27" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="time" tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} />
                  <YAxis tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} axisLine={false} />
                  <Tooltip contentStyle={{ background: '#0B1014', border: '1px solid #162430', borderRadius: '2px', color: '#E1E7EC', fontSize: '11px' }} />
                  <Line type="monotone" dataKey="dsr" stroke="#168BFF" strokeWidth={2} dot={false} isAnimationActive={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
