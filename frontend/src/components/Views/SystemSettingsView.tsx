// ============================================================
// SystemSettingsView.tsx — Hardware & Backend Configuration
// ============================================================

import SystemStatus from '../SystemStatus';
import type { SystemInfo } from '../../types/dashboard';
import './Views.css';

interface SystemSettingsViewProps {
  system: SystemInfo;
}

export default function SystemSettingsView({ system }: SystemSettingsViewProps) {
  return (
    <div className="view-page">
      <div className="view-header">
        <div>
          <span className="view-tag">CONFIGURATION &amp; HARDWARE</span>
          <h2 className="view-title">System Settings &amp; Endpoints</h2>
        </div>
        <div className="view-pill">ESP32-S3 Bring-up Profile</div>
      </div>

      <div className="view-two-col">
        <SystemStatus system={system} />

        <div className="view-card-full settings-box">
          <div className="card-header-simple">
            <span>Hardware Connection Configuration</span>
          </div>

          <div className="settings-field-group">
            <label className="field-label">TARGET CHIPSET</label>
            <input type="text" className="field-input" readOnly value="Espressif ESP32-S3 (WROOM-1 / DevKitC-1)" />
          </div>

          <div className="settings-field-group">
            <label className="field-label">SERIAL COM PORT</label>
            <input type="text" className="field-input" placeholder="COM3 / /dev/ttyUSB0 (Pending hardware arrival)" />
          </div>

          <div className="settings-field-group">
            <label className="field-label">BAUD RATE</label>
            <input type="text" className="field-input" readOnly value="921600 baud" />
          </div>

          <div className="settings-field-group">
            <label className="field-label">BACKEND REST API</label>
            <input type="text" className="field-input" readOnly value="http://localhost:8000/api/v1/detection" />
          </div>

          <div className="settings-field-group">
            <label className="field-label">WEBSOCKET TELEMETRY</label>
            <input type="text" className="field-input" readOnly value="ws://localhost:8000/ws/csi" />
          </div>
        </div>
      </div>
    </div>
  );
}
