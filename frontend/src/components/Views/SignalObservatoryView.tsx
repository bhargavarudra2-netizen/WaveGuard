// ============================================================
// SignalObservatoryView.tsx — Real Signal Telemetry Observatory
// Plots genuine HMS values or simulated CSI features without fabrication
// ============================================================

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts';
import type { SignalDataPoint, SystemInfo } from '../../types/dashboard';
import './Views.css';

interface SignalObservatoryViewProps {
  signalHistory: SignalDataPoint[];
  system: SystemInfo;
}

export default function SignalObservatoryView({ signalHistory, system }: SignalObservatoryViewProps) {
  const latest = signalHistory[signalHistory.length - 1];
  const hms = system.latestHms;
  const isHms = system.data_source === 'hardware' || system.data_source === 'replay';

  const sourceBadge =
    system.data_source === 'hardware'
      ? 'HARDWARE / LIVE'
      : system.data_source === 'replay'
      ? 'REPLAY (HMS LOG)'
      : '⚠ SIMULATED CSI';

  const hmsChartData = signalHistory
    .filter((pt) => pt.jitterValue !== null)
    .map((pt) => ({
      time: pt.time,
      jitter: Number((pt.jitterValue ?? 0).toFixed(5)),
      wander: Number((pt.wanderValue ?? 0).toFixed(5)),
      smoothScaled: pt.smoothScaled ?? 0,
      enterLevel: pt.enterLevelScaled ?? 0,
      exitLevel: pt.exitLevelScaled ?? 0,
    }));

  const simChartData = signalHistory
    .filter((pt) => pt.amplitude !== null)
    .map((pt) => ({
      time: pt.time,
      meanAmplitude: Number((pt.amplitude ?? 0).toFixed(2)),
      variance: Number((pt.variance ?? 0).toFixed(3)),
    }));

  return (
    <div className="view-page">
      <div className="view-header">
        <div>
          <span className="view-tag">
            {isHms ? 'ESP32-S3 HMS TELEMETRY STREAM' : 'CSI SIGNAL FEATURE OBSERVATORY'}
          </span>
          <h2 className="view-title">
            {isHms ? 'Live HMS Jitter, Wander & Threshold Levels' : 'RF Signal Feature Telemetry'}
          </h2>
        </div>
        <div className="view-pill">
          {sourceBadge} {isHms && hms ? `· ${hms.peer} (${hms.mac})` : ''}
        </div>
      </div>

      {isHms ? (
        <>
          <div className="view-grid-top">
            <div className="view-metric-box">
              <span className="metric-box-label">JITTER VALUE</span>
              <span className="metric-box-val">{hms ? hms.jitter_value.toFixed(5) : '--'}</span>
              <span className="metric-box-sub">Instantaneous motion jitter</span>
            </div>
            <div className="view-metric-box">
              <span className="metric-box-label">WANDER VALUE</span>
              <span className="metric-box-val">{hms ? hms.wander_value.toFixed(5) : '--'}</span>
              <span className="metric-box-sub">Presence wander baseline drift</span>
            </div>
            <div className="view-metric-box">
              <span className="metric-box-label">SMOOTH SCALED</span>
              <span className="metric-box-val">{hms ? hms.smooth_scaled.toLocaleString() : '--'}</span>
              <span className="metric-box-sub">
                Enter: {hms ? hms.enter_level_scaled.toLocaleString() : '--'} · Exit: {hms ? hms.exit_level_scaled.toLocaleString() : '--'}
              </span>
            </div>
            <div className="view-metric-box">
              <span className="metric-box-label">PACKET RATE</span>
              <span className="metric-box-val">{latest ? `${latest.packetRate.toFixed(1)} Hz` : '--'}</span>
              <span className="metric-box-sub">
                Last: {system.last_packet_received_at ? new Date(system.last_packet_received_at).toLocaleTimeString() : 'None'}
              </span>
            </div>
          </div>

          <div className="view-card-full">
            <div className="card-header-simple">
              <span>HMS Telemetry Timeline ({sourceBadge})</span>
              <span className="mono-sub">
                Init: {hms?.init_stage_name ?? '--'} · Train: {hms?.train_status_name ?? '--'} (Valid: {hms ? String(hms.train_thresholds_valid) : '--'})
              </span>
            </div>
            <div className="chart-wrapper-h300">
              <ResponsiveContainer width="100%" height={260}>
                <LineChart data={hmsChartData} margin={{ top: 10, right: 16, left: -10, bottom: 0 }}>
                  <CartesianGrid stroke="#131E27" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="time" tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} />
                  <YAxis yAxisId="left" tick={{ fill: '#00E5A0', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} axisLine={false} />
                  <YAxis yAxisId="right" orientation="right" tick={{ fill: '#168BFF', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} axisLine={false} />
                  <Tooltip
                    contentStyle={{
                      background: '#0B1014',
                      border: '1px solid #162430',
                      borderRadius: '2px',
                      color: '#E1E7EC',
                      fontSize: '11px',
                    }}
                  />
                  <Legend verticalAlign="top" align="right" wrapperStyle={{ paddingBottom: '10px', fontSize: '11px', fontFamily: 'monospace' }} />
                  <Line yAxisId="left" type="monotone" dataKey="jitter" name="Jitter Value" stroke="#00E5A0" strokeWidth={2} dot={false} isAnimationActive={false} />
                  <Line yAxisId="left" type="monotone" dataKey="wander" name="Wander Value" stroke="#FFB74D" strokeWidth={1.6} dot={false} isAnimationActive={false} />
                  <Line yAxisId="right" type="monotone" dataKey="smoothScaled" name="Smooth Scaled" stroke="#168BFF" strokeWidth={1.6} dot={false} isAnimationActive={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </>
      ) : (
        <>
          <div className="view-grid-top">
            <div className="view-metric-box">
              <span className="metric-box-label">MEAN AMPLITUDE</span>
              <span className="metric-box-val">{latest?.amplitude !== null && latest?.amplitude !== undefined ? latest.amplitude.toFixed(2) : '--'}</span>
              <span className="metric-box-sub">Simulated subcarrier average</span>
            </div>
            <div className="view-metric-box">
              <span className="metric-box-label">CHANNEL VARIANCE</span>
              <span className="metric-box-val">{latest?.variance !== null && latest?.variance !== undefined ? latest.variance.toFixed(3) : '--'}</span>
              <span className="metric-box-sub">Temporal σ² variance</span>
            </div>
            <div className="view-metric-box">
              <span className="metric-box-label">DYNAMIC RATIO (DSR)</span>
              <span className="metric-box-val">{latest?.dynamicRatio !== null && latest?.dynamicRatio !== undefined ? latest.dynamicRatio.toFixed(4) : '--'}</span>
              <span className="metric-box-sub">Simulated DSR</span>
            </div>
            <div className="view-metric-box">
              <span className="metric-box-label">PACKET RATE</span>
              <span className="metric-box-val">{latest ? `${latest.packetRate.toFixed(1)} Hz` : '--'}</span>
              <span className="metric-box-sub">Simulator ingestion rate</span>
            </div>
          </div>

          <div className="view-card-full">
            <div className="card-header-simple">
              <span>Simulated Temporal CSI Feature Dynamics</span>
              <span className="mono-sub">Synthetic CSI Stream</span>
            </div>
            <div className="chart-wrapper-h300">
              <ResponsiveContainer width="100%" height={260}>
                <LineChart data={simChartData} margin={{ top: 10, right: 10, left: -20, bottom: 0 }}>
                  <CartesianGrid stroke="#131E27" strokeDasharray="3 3" vertical={false} />
                  <XAxis dataKey="time" tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} />
                  <YAxis tick={{ fill: '#607282', fontSize: 10, fontFamily: 'monospace' }} tickLine={false} axisLine={false} />
                  <Tooltip contentStyle={{ background: '#0B1014', border: '1px solid #162430', borderRadius: '2px', color: '#E1E7EC', fontSize: '11px' }} />
                  <Legend verticalAlign="top" align="right" wrapperStyle={{ paddingBottom: '10px', fontSize: '11px', fontFamily: 'monospace' }} />
                  <Line type="monotone" dataKey="meanAmplitude" name="Mean Amplitude" stroke="#00E5A0" strokeWidth={2} dot={false} isAnimationActive={false} />
                  <Line type="monotone" dataKey="variance" name="Variance (σ²)" stroke="#FF4545" strokeWidth={1.5} dot={false} isAnimationActive={false} />
                </LineChart>
              </ResponsiveContainer>
            </div>
          </div>
        </>
      )}
    </div>
  );
}
