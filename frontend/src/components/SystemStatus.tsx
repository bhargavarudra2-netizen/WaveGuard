// ============================================================
// SystemStatus.tsx — Hardware, Replay & Connection Status Panel
// ============================================================

import type { SystemInfo } from '../types/dashboard';
import './SystemStatus.css';

interface SystemStatusProps {
  system: SystemInfo;
}

interface StatusRowProps {
  label: string;
  value: string;
  connected?: boolean | 'stale' | 'simulated' | 'connecting';
}

function StatusRow({ label, value, connected }: StatusRowProps) {
  let valueClass = 'sysrow-value';
  let dotClass = 'sysrow-dot';

  if (connected === true) {
    valueClass += ' sysrow-value--on';
    dotClass += ' sysrow-dot--green';
  } else if (connected === 'stale') {
    valueClass += ' sysrow-value--stale';
    dotClass += ' sysrow-dot--stale';
  } else if (connected === 'connecting') {
    valueClass += ' sysrow-value--stale';
    dotClass += ' sysrow-dot--stale';
  } else if (connected === 'simulated') {
    valueClass += ' sysrow-value--simulated';
    dotClass += ' sysrow-dot--blue';
  } else if (connected === false) {
    valueClass += ' sysrow-value--off';
    dotClass += ' sysrow-dot--red';
  } else {
    valueClass += ' sysrow-value--neutral';
  }

  return (
    <div className="sysrow">
      <span className="sysrow-label">{label}</span>
      <span className={valueClass}>
        {connected !== undefined && <span className={dotClass} />}
        {value}
      </span>
    </div>
  );
}

export default function SystemStatus({ system }: SystemStatusProps) {
  const isBackendOnline = system.backendConnected && system.backend_status !== 'stopped';
  const isHardware = system.data_source === 'hardware';
  const isReplay = system.data_source === 'replay';

  let deviceConnectedProp: boolean | 'stale' | 'simulated' | 'connecting' = false;
  let deviceLabel = 'DISCONNECTED';

  if (system.data_stale) {
    deviceConnectedProp = 'stale';
    deviceLabel = 'STALE';
  } else if (system.device_connection_status === 'connected') {
    deviceConnectedProp = true;
    deviceLabel = 'CONNECTED (HARDWARE / LIVE)';
  } else if (system.device_connection_status === 'connecting') {
    deviceConnectedProp = 'connecting';
    deviceLabel = 'CONNECTING';
  } else if (system.device_connection_status === 'replay') {
    deviceConnectedProp = 'simulated';
    deviceLabel = 'REPLAY';
  } else if (system.device_connection_status === 'simulated') {
    deviceConnectedProp = 'simulated';
    deviceLabel = 'SIMULATED';
  }

  const uptimeMins = Math.floor(system.uptime_seconds / 60);
  const uptimeSecs = Math.floor(system.uptime_seconds % 60);
  const uptimeStr = `${uptimeMins}m ${uptimeSecs}s`;

  const sourceBanner = isHardware
    ? 'HARDWARE / LIVE'
    : isReplay
    ? 'REPLAY (SAVED HMS LOG)'
    : 'SIMULATED';

  return (
    <div className="wg-card system-card">
      <div className="card-header">
        <span className="card-label">SYSTEM &amp; SOURCE STATUS</span>
      </div>

      <div className="system-rows">
        <StatusRow
          label="Backend Service"
          value={isBackendOnline ? 'RUNNING' : 'OFFLINE'}
          connected={isBackendOnline}
        />
        <StatusRow
          label="Active Source"
          value={sourceBanner}
          connected={isHardware ? true : 'simulated'}
        />
        <StatusRow
          label="Connection State"
          value={deviceLabel}
          connected={deviceConnectedProp}
        />
        <StatusRow
          label="Detection Engine"
          value={system.detection_engine_status.toUpperCase()}
          connected={system.detection_engine_status === 'active'}
        />
        <StatusRow
          label="Stream Health"
          value={system.data_stale ? 'STALE (> 3.0s TIMEOUT)' : 'OK'}
          connected={system.data_stale ? 'stale' : true}
        />
        <StatusRow
          label="Last Packet Arrival"
          value={
            system.last_packet_received_at
              ? new Date(system.last_packet_received_at).toLocaleTimeString()
              : 'None received'
          }
        />
        {system.serial_port && (
          <StatusRow
            label="Serial Port"
            value={`${system.serial_port} @ ${system.baudrate ?? 921600} baud`}
          />
        )}
        {system.replay_file && (
          <StatusRow
            label="Replay Progress"
            value={`${system.replay_index ?? 0} / ${system.replay_total ?? 0} (${system.replay_speed ?? 1}x)`}
          />
        )}
        <StatusRow label="Service Uptime" value={uptimeStr} />
      </div>

      <div
        className="system-disclaimer-box"
        style={{
          borderColor: system.data_stale
            ? '#FF4545'
            : isHardware && system.device_connection_status === 'connected'
            ? '#00E5A0'
            : isHardware
            ? '#FFB74D'
            : '#168BFF',
          background: system.data_stale ? 'rgba(255, 69, 69, 0.08)' : undefined,
        }}
      >
        <p
          className="sys-disclaimer-title"
          style={{
            color: system.data_stale
              ? '#FF4545'
              : isHardware && system.device_connection_status === 'connected'
              ? '#00E5A0'
              : isHardware
              ? '#FFB74D'
              : '#168BFF',
          }}
        >
          {system.data_stale
            ? '⚠ Watchdog: Data Stream Stale'
            : isHardware && system.device_connection_status === 'connected'
            ? '● ESP32-S3 Hardware Live'
            : isHardware
            ? '⚠ Hardware Disconnected'
            : isReplay
            ? '▶ HMS Telemetry Replay Mode'
            : 'ℹ Synthetic CSI Simulation Mode'}
        </p>
        <p className="sys-disclaimer-text">
          {system.data_stale
            ? 'No telemetry arrived for >3.0s. Motion and Presence are held UNKNOWN.'
            : system.last_error
            ? system.last_error
            : isHardware
            ? 'Live HMS telemetry from ESP32-S3 CH343 serial connection.'
            : isReplay
            ? `Replaying saved HMS serial capture (${system.replay_file || 'log'}). Marked REPLAY / SIMULATED.`
            : 'Synthetic CSI stream active for baseline testing.'}
        </p>
      </div>
    </div>
  );
}
