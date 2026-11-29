// ============================================================
// DocumentationView.tsx — In-App Technical Documentation
// ============================================================

import './Views.css';

export default function DocumentationView() {
  return (
    <div className="view-page">
      <div className="view-header">
        <div>
          <span className="view-tag">SYSTEM REFERENCE &amp; ACADEMIC FOUNDATIONS</span>
          <h2 className="view-title">WAVEGUARD Architecture &amp; Documentation</h2>
        </div>
        <div className="view-pill">B.Tech Minor Project Reference</div>
      </div>

      <div className="doc-grid">
        <div className="doc-card">
          <h4 className="doc-card-title">1. What is CSI?</h4>
          <p className="doc-card-body">
            Wi-Fi Channel State Information (CSI) measures how a wireless signal propagates through an environment from transmitter to receiver across individual OFDM subcarriers. It reports both amplitude attenuation and phase shift for each subcarrier.
          </p>
          <div className="doc-card-formula">
            <code>H(f) = Y(f) / X(f) = |H(f)| · e^j∠H(f)</code>
          </div>
        </div>

        <div className="doc-card">
          <h4 className="doc-card-title">2. Why CSI over RSSI?</h4>
          <p className="doc-card-body">
            RSSI is a single scalar number averaging total power across all paths and frequencies, making it heavily susceptible to multipath fading and noise. CSI provides 64 to 128 individual frequency channels, enabling fine-grained detection of subtle human body movements.
          </p>
        </div>

        <div className="doc-card">
          <h4 className="doc-card-title">3. Espressif ESP-CSI Firmware</h4>
          <p className="doc-card-body">
            Derived from the official Espressif <code>esp-csi</code> repository. The ESP32-S3 firmware operates in promiscuous mode, listening for broadcast packets and emitting 25-column CSV lines over serial at 921600 baud.
          </p>
        </div>

        <div className="doc-card">
          <h4 className="doc-card-title">4. Privacy-Preserving Sensing</h4>
          <p className="doc-card-body">
            Unlike cameras or microphones, Wi-Fi sensing captures no visual or acoustic biometric data. It measures only physical RF field distortions, providing true zero-invasion presence intelligence for smart buildings and private spaces.
          </p>
        </div>
      </div>
    </div>
  );
}
