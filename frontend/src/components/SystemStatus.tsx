// ============================================================
// SystemStatus.tsx — Hardware & connection status panel
// ============================================================
// IMPORTANT: Hardware is NOT connected. This panel always
// reflects the true state of the system (demo/simulated).
// Never show hardware as connected when it is not.
// ============================================================

import type { SystemInfo } from '../types/dashboard';
import './SystemStatus.css';

interface SystemStatusProps {
  system: SystemInfo;
}

interface StatusRowProps {
  label: string;
  value: string;
  connected?: boolean; // true = green, false = red, undefined = neutral
}

/** A single row in the status panel */
function StatusRow({ label, value, connected }: StatusRowProps) {
  let valueClass = 'sysrow-value';
  if (connected === true) valueClass += ' sysrow-value--on';
  else if (connected === false) valueClass += ' sysrow-value--off';
  else valueClass += ' sysrow-value--neutral';

  return (
    <div className="sysrow">
      <span className="sysrow-label">{label}</span>
      <span className={valueClass}>
        {connected !== undefined && (
          <span className={`sysrow-dot ${connected ? 'sysrow-dot--green' : 'sysrow-dot--red'}`} />
        )}
        {value}
      </span>
    </div>
  );
}

export default function SystemStatus({ system }: SystemStatusProps) {
  return (
    <div className="wg-card system-card">
      {/* Header */}
      <div className="card-header">
        <span className="card-label">SYSTEM &amp; HARDWARE STATUS</span>
      </div>

      {/* Status rows */}
      <div className="system-rows">
        <StatusRow
          label="Application Status"
          value={system.appStatus}
          connected={system.appStatus === 'ONLINE'}
        />
        <StatusRow
          label="Operating Mode"
          value={system.operatingMode}
          connected={undefined}
        />
        <StatusRow
          label="Data Source"
          value={system.dataSource}
          connected={undefined}
        />
        <StatusRow
          label="ESP32 Device"
          value={system.esp32Connected ? 'CONNECTED' : 'NOT CONNECTED'}
          connected={system.esp32Connected}
        />
        <StatusRow
          label="Backend API"
          value={system.backendConnected ? 'CONNECTED' : 'NOT CONNECTED'}
          connected={system.backendConnected}
        />
      </div>

      {/* Important disclaimer box */}
      <div className="system-disclaimer-box">
        <p className="sys-disclaimer-title">⚠ Hardware Not Connected</p>
        <p className="sys-disclaimer-text">
          No ESP32 device or backend API is connected. All data shown in this dashboard is
          simulated for demonstration purposes.
        </p>
      </div>

      {/* Future integration note */}
      <div className="system-integration-note">
        <p className="int-note-title">Future Integration</p>
        <ul className="int-note-list">
          <li>REST API endpoint: <code>/api/v1/detection</code></li>
          <li>WebSocket feed: <code>ws://&lt;server&gt;/ws/csi</code></li>
          <li>Data format: JSON DetectionPayload</li>
        </ul>
      </div>
    </div>
  );
}
