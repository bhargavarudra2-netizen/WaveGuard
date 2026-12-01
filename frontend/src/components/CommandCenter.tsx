// ============================================================
// CommandCenter.tsx — Primary View of WAVEGUARD Observatory
// Supports ESP32-S3 Live HMS Telemetry, HMS Replay, & CSI Simulator
// ============================================================

import {
  AreaChart,
  Area,
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  Legend,
  ResponsiveContainer,
} from 'recharts';
import SourceControlsBar from './SourceControlsBar';
import type {
  OccupancyStatus,
  SignalDataPoint,
  DetectionPayload,
  SystemInfo,
} from '../types/dashboard';
import type { SimulationMode, SourceSwitchRequest } from '../types/api';
import './CommandCenter.css';

interface CommandCenterProps {
  occupancy: OccupancyStatus;
  detection: DetectionPayload;
  signalHistory: SignalDataPoint[];
  system: SystemInfo;
  isRunning: boolean;
  isTransitioning: boolean;
  onStart: () => void;
  onStop: () => void;
  onSwitchSource: (req: SourceSwitchRequest) => Promise<void>;
  onForceState: (mode: SimulationMode) => void;
}

function getConnectionDisplay(system: SystemInfo): { label: string; color: string; sub: string } {
  if (system.data_stale) {
    return {
      label: 'STALE',
      color: '#FF4545',
      sub: 'No telemetry > 3.0s',
    };
  }
  const st = system.device_connection_status;
  if (system.data_source === 'hardware') {
    if (st === 'connected') {
      return {
        label: 'CONNECTED',
        color: '#00E5A0',
        sub: `HARDWARE / LIVE (${system.serial_port || 'Serial'})`,
      };
    }
    if (st === 'connecting') {
      return {
        label: 'CONNECTING',
        color: '#FFB74D',
        sub: `Opening ${system.serial_port || 'serial'}...`,
      };
    }
    return {
      label: 'DISCONNECTED',
      color: '#FF6B6B',
      sub: 'No hardware connected',
    };
  }
  if (system.data_source === 'replay') {
    if (st === 'replay') {
      return {
        label: 'REPLAY',
        color: '#168BFF',
        sub: `${system.replay_index ?? 0}/${system.replay_total ?? 0} @ ${system.replay_speed ?? 1}x`,
      };
    }
    return {
      label: 'DISCONNECTED',
      color: '#8899A6',
      sub: system.replay_state === 'completed' ? 'Replay completed' : 'Replay stopped',
    };
  }
  return {
    label: 'SIMULATED',
    color: '#168BFF',
    sub: 'Synthetic CSI generator',
  };
}

export default function CommandCenter({
  occupancy,
  detection,
  signalHistory,
  system,
  isRunning,
  isTransitioning,
  onStart,
  onStop,
  onSwitchSource,
  onForceState,
}: CommandCenterProps) {
  const latest = signalHistory[signalHistory.length - 1];
  const hms = system.latestHms;
  const isHmsMode = system.data_source === 'hardware' || system.data_source === 'replay';
  const dataStale = system.data_stale;

  const conn = getConnectionDisplay(system);
  const motionLabel = dataStale
    ? 'UNKNOWN'
    : detection.motion_state || (detection.motion === 'active' ? 'ACTIVE' : 'INACTIVE');
  const presenceLabel = dataStale
    ? 'UNKNOWN'
    : detection.presence_state || (occupancy === 'occupied' ? 'PRESENT' : occupancy === 'empty' ? 'ABSENT' : 'UNKNOWN');

  const thresholdsInvalid = isHmsMode && hms && !hms.train_thresholds_valid;
  const presenceDisplay =
    presenceLabel === 'UNKNOWN' && thresholdsInvalid
      ? 'UNKNOWN / NOT CALIBRATED'
      : presenceLabel;

  const lastPktStr = system.last_packet_received_at
    ? new Date(system.last_packet_received_at).toLocaleTimeString('en-US', { hour12: false })
    : 'None';

  const packetRateStr = `${(latest?.packetRate ?? 0).toFixed(1)} Hz`;

  const sourceBadge =
    system.data_source === 'hardware'
      ? 'HARDWARE / LIVE'
      : system.data_source === 'replay'
      ? 'REPLAY'
      : 'SIMULATED';

  // Filter points that belong to the active visualization path
  const hmsChartData = signalHistory
    .filter((pt) => pt.jitterValue !== null && pt.smoothScaled !== null)
    .map((pt) => ({
      time: pt.time,
      jitter: Number((pt.jitterValue ?? 0).toFixed(5)),
      wander: Number((pt.wanderValue ?? 0).toFixed(5)),
      smoothScaled: pt.smoothScaled ?? 0,
    }));

  const simChartData = signalHistory.filter((pt) => pt.amplitude !== null);

  return (
    <div className="command-center-root" style={{ overflowY: 'auto' }}>
      {/* Watchdog Stale Warning Banner */}
      {dataStale && (
        <div
          role="alert"
          style={{
            background: 'rgba(255, 69, 69, 0.14)',
            border: '1px solid #FF4545',
            borderRadius: '2px',
            padding: '8px 14px',
            marginBottom: '10px',
            display: 'flex',
            justifyContent: 'space-between',
            alignItems: 'center',
            color: '#FF6B6B',
            fontSize: '12px',
            flexShrink: 0,
          }}
        >
          <div>
            <strong>⚠ WATCHDOG TIMEOUT: Stream STALE (&gt; 3.0s silence)</strong>
            <span style={{ marginLeft: '10px', opacity: 0.9 }}>
              Last packet: {lastPktStr}. Motion and Presence reset to UNKNOWN.
            </span>
          </div>
          <span
            style={{
              fontFamily: 'monospace',
              fontSize: '11px',
              background: '#FF4545',
              color: '#0B1014',
              padding: '2px 6px',
              fontWeight: 700,
            }}
          >
            STALE
          </span>
        </div>
      )}

      {/* Source Selection & Start/Stop Bar */}
      <SourceControlsBar
        system={system}
        isRunning={isRunning}
        isTransitioning={isTransitioning}
        onStart={onStart}
        onStop={onStop}
        onSwitchSource={onSwitchSource}
      />

      {/* 1. Primary 4 Status Cards */}
      <section className="command-cards-grid">
        {/* Card A: Motion Status */}
        <div className="command-card">
          <div className="card-top-row">
            <span className="command-card-label">Motion Status</span>
            {system.data_source === 'simulated' && (
              <div className="override-chips" title="Simulator scenario controls">
                <button type="button" className="chip" onClick={() => onForceState('movement')}>MOV</button>
                <button type="button" className="chip" onClick={() => onForceState('stationary')}>STA</button>
                <button type="button" className="chip" onClick={() => onForceState('empty')}>EMP</button>
                <button type="button" className="chip" onClick={() => onForceState('cycle')}>CYC</button>
              </div>
            )}
            {isHmsMode && hms && (
              <span style={{ fontSize: '10px', fontFamily: 'var(--font-mono)', color: 'var(--muted)' }}>
                FSM: {hms.state_name}
              </span>
            )}
          </div>
          <div
            className={`command-card-value ${
              motionLabel === 'ACTIVE' ? 'val-occupied' : 'val-neutral'
            }`}
            style={{
              color:
                motionLabel === 'ACTIVE'
                  ? '#00E5A0'
                  : motionLabel === 'UNKNOWN'
                  ? '#FF6B6B'
                  : '#E1E7EC',
            }}
          >
            {motionLabel}
          </div>
          <div className="command-card-sub">
            {isHmsMode && hms
              ? `Jitter: ${hms.jitter_value.toFixed(4)} · Init: ${hms.init_stage_name}`
              : detection.details?.reason || 'Motion telemetry'}
          </div>
        </div>

        {/* Card B: Presence Status (Never inferred from motion!) */}
        <div className="command-card">
          <div className="card-top-row">
            <span className="command-card-label">Presence Status</span>
            <span
              style={{
                fontSize: '10px',
                fontFamily: 'var(--font-mono)',
                color: thresholdsInvalid ? '#FFB74D' : 'var(--muted)',
              }}
            >
              {isHmsMode && hms
                ? hms.train_thresholds_valid
                  ? 'CALIBRATED'
                  : 'UNCALIBRATED'
                : sourceBadge}
            </span>
          </div>
          <div
            className="command-card-value"
            style={{
              fontSize: presenceDisplay.length > 14 ? '14px' : '18px',
              color:
                presenceLabel === 'PRESENT'
                  ? '#00E5A0'
                  : presenceLabel === 'ABSENT'
                  ? '#168BFF'
                  : '#FFB74D',
            }}
          >
            {presenceDisplay}
          </div>
          <div className="command-card-sub">
            {thresholdsInvalid
              ? `⚠ Calibration invalid (samples: ${hms.train_sample_count})`
              : detection.confidence !== null
              ? `Confidence: ${Math.round(detection.confidence * 100)}%`
              : isHmsMode
              ? 'Not inferred from motion'
              : 'Evaluating baseline'}
          </div>
        </div>

        {/* Card C: Connection & Source Status */}
        <div className="command-card">
          <div className="card-top-row">
            <span className="command-card-label">Connection Status</span>
            <span
              style={{
                fontSize: '10px',
                fontFamily: 'var(--font-mono)',
                padding: '1px 6px',
                border: '1px solid rgba(255,255,255,0.12)',
                color: system.data_source === 'hardware' ? '#00E5A0' : '#168BFF',
              }}
            >
              {sourceBadge}
            </span>
          </div>
          <div className="command-card-value" style={{ color: conn.color }}>
            {conn.label}
          </div>
          <div className="command-card-sub">
            {conn.sub} · {packetRateStr} · Last: {lastPktStr}
          </div>
        </div>

        {/* Card D: Real Signal Metrics */}
        <div className="command-card">
          <div className="card-top-row">
            <span className="command-card-label">
              {isHmsMode ? 'HMS Signal Metrics' : 'RF Signal Metrics'}
            </span>
            <span style={{ fontSize: '10px', fontFamily: 'var(--font-mono)', color: 'var(--muted)' }}>
              {isHmsMode && hms ? `${hms.peer} (${hms.mac})` : '2.4 GHz CSI'}
            </span>
          </div>
          {isHmsMode && hms ? (
            <>
              <div className="command-card-value" style={{ fontSize: '14px', fontFamily: 'var(--font-mono)' }}>
                Smooth: {hms.smooth_scaled.toLocaleString()}
              </div>
              <div className="command-card-sub" style={{ fontFamily: 'var(--font-mono)', fontSize: '10.5px' }}>
                W: {hms.wander_value.toFixed(4)} | En: {hms.enter_level_scaled.toLocaleString()} | Ex: {hms.exit_level_scaled.toLocaleString()}
              </div>
            </>
          ) : (
            <>
              <div className="command-card-value val-rssi">
                {latest?.strength !== null && latest?.strength !== undefined
                  ? `${latest.strength.toFixed(1)} dBm`
                  : '-- dBm'}
              </div>
              <div className="command-card-sub">
                Var: {latest?.variance !== null && latest?.variance !== undefined ? latest.variance.toFixed(3) : '--'} · Rate: {packetRateStr}
              </div>
            </>
          )}
        </div>
      </section>

      {/* 2. Live Telemetry Chart */}
      <section className="telemetry-waveform-section">
        <div className="telemetry-header">
          <div className="telemetry-title-block">
            <div className="telemetry-meta">
              {sourceBadge} · {packetRateStr} · Last sample: {lastPktStr}
            </div>
            <h3 className="telemetry-heading">
              {isHmsMode
                ? 'Live HMS Signal Telemetry (Jitter, Wander & Smoothed Signal)'
                : 'Simulated Mean CSI Subcarrier Amplitude'}
            </h3>
          </div>
          <div className="telemetry-status-right">
            <span className={`streaming-dot ${isRunning && !dataStale ? 'dot--live' : 'dot--paused'}`} />
            <span className="streaming-text">
              {dataStale ? 'STALE' : isRunning ? sourceBadge : 'STOPPED'}
            </span>
          </div>
        </div>

        <div className="waveform-chart-wrap" style={{ minHeight: '220px' }}>
          {isHmsMode ? (
            hmsChartData.length === 0 ? (
              <div style={{
                height: '100%',
                display: 'flex',
                alignItems: 'center',
                justifyContent: 'center',
                color: 'var(--muted)',
                fontFamily: 'var(--font-mono)',
                fontSize: '12px',
              }}>
                Waiting for incoming HMS telemetry samples...
              </div>
            ) : (
              <ResponsiveContainer width="100%" height="100%">
                <LineChart data={hmsChartData} margin={{ top: 8, right: 16, left: -10, bottom: 0 }}>
                  <CartesianGrid stroke="#131E27" strokeDasharray="3 3" vertical={false} />
                  <XAxis
                    dataKey="time"
                    tick={{ fill: '#607282', fontSize: 10, fontFamily: 'ui-monospace, Consolas, monospace' }}
                    tickLine={false}
                    axisLine={{ stroke: '#131E27' }}
                    interval="preserveStartEnd"
                  />
                  <YAxis
                    yAxisId="left"
                    tick={{ fill: '#00E5A0', fontSize: 10, fontFamily: 'ui-monospace, Consolas, monospace' }}
                    tickLine={false}
                    axisLine={false}
                  />
                  <YAxis
                    yAxisId="right"
                    orientation="right"
                    tick={{ fill: '#168BFF', fontSize: 10, fontFamily: 'ui-monospace, Consolas, monospace' }}
                    tickLine={false}
                    axisLine={false}
                  />
                  <Tooltip
                    contentStyle={{
                      background: '#0B1014',
                      border: '1px solid #162430',
                      borderRadius: '2px',
                      color: '#E1E7EC',
                      fontSize: '11px',
                    }}
                  />
                  <Legend wrapperStyle={{ fontSize: '11px', fontFamily: 'monospace' }} />
                  <Line
                    yAxisId="left"
                    type="monotone"
                    dataKey="jitter"
                    name="Jitter Value"
                    stroke="#00E5A0"
                    strokeWidth={2}
                    dot={false}
                    isAnimationActive={false}
                  />
                  <Line
                    yAxisId="left"
                    type="monotone"
                    dataKey="wander"
                    name="Wander Value"
                    stroke="#FFB74D"
                    strokeWidth={1.6}
                    dot={false}
                    isAnimationActive={false}
                  />
                  <Line
                    yAxisId="right"
                    type="monotone"
                    dataKey="smoothScaled"
                    name="Smooth Scaled"
                    stroke="#168BFF"
                    strokeWidth={1.5}
                    dot={false}
                    isAnimationActive={false}
                  />
                </LineChart>
              </ResponsiveContainer>
            )
          ) : (
            <ResponsiveContainer width="100%" height="100%">
              <AreaChart data={simChartData} margin={{ top: 8, right: 12, left: -22, bottom: 0 }}>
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
                  tick={{ fill: '#607282', fontSize: 11, fontFamily: 'ui-monospace, Consolas, monospace' }}
                  tickLine={false}
                  axisLine={false}
                />
                <Tooltip
                  contentStyle={{
                    background: '#0B1014',
                    border: '1px solid #162430',
                    borderRadius: '2px',
                    color: '#E1E7EC',
                    fontSize: '11px',
                  }}
                />
                <Area
                  type="monotone"
                  dataKey="amplitude"
                  name="Mean Amplitude (Simulated)"
                  stroke="#00E5A0"
                  strokeWidth={2}
                  fill="url(#csiWaveGradient)"
                  dot={false}
                  isAnimationActive={false}
                />
              </AreaChart>
            </ResponsiveContainer>
          )}
        </div>
      </section>
    </div>
  );
}
