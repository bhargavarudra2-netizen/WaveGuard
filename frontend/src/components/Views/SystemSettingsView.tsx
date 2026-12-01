// ============================================================
// SystemSettingsView.tsx — Hardware, Replay & Endpoint Configuration
// ============================================================

import SystemStatus from '../SystemStatus';
import SourceControlsBar from '../SourceControlsBar';
import type { SystemInfo } from '../../types/dashboard';
import type { SourceSwitchRequest } from '../../types/api';
import './Views.css';

interface SystemSettingsViewProps {
  system: SystemInfo;
  isRunning: boolean;
  isTransitioning: boolean;
  onStart: () => void;
  onStop: () => void;
  onSwitchSource: (req: SourceSwitchRequest) => Promise<void>;
}

export default function SystemSettingsView({
  system,
  isRunning,
  isTransitioning,
  onStart,
  onStop,
  onSwitchSource,
}: SystemSettingsViewProps) {
  const hms = system.latestHms;

  return (
    <div className="view-page">
      <div className="view-header">
        <div>
          <span className="view-tag">CONFIGURATION &amp; HARDWARE</span>
          <h2 className="view-title">System Settings, Source Switch &amp; Endpoints</h2>
        </div>
        <div className="view-pill">ESP32-S3-N16R8 · CH343 USB Serial · 921600 baud</div>
      </div>

      <SourceControlsBar
        system={system}
        isRunning={isRunning}
        isTransitioning={isTransitioning}
        onStart={onStart}
        onStop={onStop}
        onSwitchSource={onSwitchSource}
      />

      <div className="view-two-col">
        <SystemStatus system={system} />

        <div className="view-card-full settings-box">
          <div className="card-header-simple">
            <span>Device &amp; Protocol Configuration</span>
          </div>

          <div className="settings-field-group">
            <label className="field-label">TARGET CHIPSET &amp; FIRMWARE</label>
            <input
              type="text"
              className="field-input"
              readOnly
              value="ESP32-S3-N16R8 · esp-radar/wifi_sensing_demo (HMS JSON)"
            />
          </div>

          <div className="settings-field-group">
            <label className="field-label">ACTIVE SERIAL PORT</label>
            <input
              type="text"
              className="field-input"
              readOnly
              value={system.serial_port ? `${system.serial_port} @ ${system.baudrate ?? 921600} baud` : 'Not selected (set WAVEGUARD_SERIAL_PORT or choose above)'}
            />
          </div>

          <div className="settings-field-group">
            <label className="field-label">PEER / AP BSSID</label>
            <input
              type="text"
              className="field-input"
              readOnly
              value={hms ? `${hms.peer} (${hms.mac})` : 'Waiting for HMS telemetry'}
            />
          </div>

          <div className="settings-field-group">
            <label className="field-label">PRESENCE CALIBRATION STATE</label>
            <input
              type="text"
              className="field-input"
              readOnly
              value={
                hms
                  ? `Valid: ${hms.train_thresholds_valid} · Status: ${hms.train_status_name} · Samples: ${hms.train_sample_count}`
                  : 'N/A'
              }
            />
          </div>

          <div className="settings-field-group">
            <label className="field-label">WEBSOCKET TELEMETRY</label>
            <input type="text" className="field-input" readOnly value="ws://localhost:8000/ws/live" />
          </div>
        </div>
      </div>
    </div>
  );
}
