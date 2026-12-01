// ============================================================
// Header.tsx — Compact Topbar for WAVEGUARD Observatory
// ============================================================

import { useEffect, useState } from 'react';
import type { ActiveTab, SystemInfo } from '../types/dashboard';
import './Header.css';

interface HeaderProps {
  activeTab: ActiveTab;
  isRunning: boolean;
  isTransitioning?: boolean;
  onToggleSimulation: () => void;
  onToggleSidebar: () => void;
  isSidebarCollapsed?: boolean;
  system: SystemInfo;
}

const TAB_TITLES: Record<ActiveTab, { category: string; subtitle: string }> = {
  command: {
    category: 'COMMAND CENTER',
    subtitle: 'Live motion & presence telemetry (ESP32-S3 HMS / Replay / Simulator)',
  },
  observatory: {
    category: 'SIGNAL OBSERVATORY',
    subtitle: 'Real-time HMS jitter, wander, smooth envelope & RF features',
  },
  monitoring: {
    category: 'ROOM MONITORING',
    subtitle: 'Decoupled motion activity & calibrated presence status',
  },
  history: {
    category: 'ACTIVITY HISTORY',
    subtitle: 'Chronological motion, device, replay & watchdog event ledger',
  },
  analytics: {
    category: 'ANALYTICS',
    subtitle: 'Signal envelope threshold comparison & temporal trajectories',
  },
  assistant: {
    category: 'CLAUDE ASSISTANT',
    subtitle: 'Wi-Fi CSI & HMS protocol diagnostics reference',
  },
  settings: {
    category: 'SYSTEM SETTINGS',
    subtitle: 'ESP32-S3 serial port, HMS replay & backend controls',
  },
  docs: {
    category: 'DOCUMENTATION',
    subtitle: 'WiFi CSI physical layer & ESP-IDF HMS firmware reference',
  },
};

export default function Header({
  activeTab,
  isRunning,
  isTransitioning = false,
  onToggleSimulation,
  onToggleSidebar,
  isSidebarCollapsed = false,
  system,
}: HeaderProps) {
  const [now, setNow] = useState(() => new Date());

  useEffect(() => {
    const timer = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(timer);
  }, []);

  const timeStr = now.toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  });

  const tabInfo = TAB_TITLES[activeTab] || TAB_TITLES.command;
  const dataStale = system.data_stale;
  const backendOnline = system.backendConnected;
  const connStatus = system.device_connection_status;

  let badgeLabel = 'SIMULATED';
  let badgeColor = '#168BFF';
  let badgeBg = 'rgba(22, 139, 255, 0.14)';

  if (dataStale) {
    badgeLabel = 'STALE';
    badgeColor = '#FF6B6B';
    badgeBg = 'rgba(255, 69, 69, 0.2)';
  } else if (!backendOnline) {
    badgeLabel = 'DISCONNECTED';
    badgeColor = '#FF6B6B';
    badgeBg = 'rgba(255, 69, 69, 0.2)';
  } else if (system.data_source === 'hardware') {
    if (connStatus === 'connected') {
      badgeLabel = 'HARDWARE / LIVE';
      badgeColor = '#00E5A0';
      badgeBg = 'rgba(0, 229, 160, 0.14)';
    } else if (connStatus === 'connecting') {
      badgeLabel = 'CONNECTING';
      badgeColor = '#FFB74D';
      badgeBg = 'rgba(255, 183, 77, 0.16)';
    } else {
      badgeLabel = 'HW DISCONNECTED';
      badgeColor = '#FF6B6B';
      badgeBg = 'rgba(255, 69, 69, 0.2)';
    }
  } else if (system.data_source === 'replay') {
    badgeLabel = connStatus === 'replay' ? 'REPLAY' : 'REPLAY STOPPED';
    badgeColor = connStatus === 'replay' ? '#168BFF' : '#8899A6';
    badgeBg = 'rgba(22, 139, 255, 0.14)';
  }

  return (
    <header className="topbar-root">
      <div className="topbar-left">
        <button
          type="button"
          className="hamburger-btn"
          onClick={onToggleSidebar}
          aria-label={isSidebarCollapsed ? 'Expand navigation sidebar' : 'Collapse navigation sidebar'}
          aria-expanded={!isSidebarCollapsed}
          title={isSidebarCollapsed ? 'Expand sidebar' : 'Collapse sidebar'}
        >
          <svg
            className="hamburger-icon"
            width="18"
            height="18"
            viewBox="0 0 24 24"
            fill="none"
            stroke="currentColor"
            strokeWidth="2"
            strokeLinecap="round"
            strokeLinejoin="round"
            aria-hidden="true"
          >
            <line x1="3" y1="6" x2="21" y2="6" />
            <line x1="3" y1="12" x2="21" y2="12" />
            <line x1="3" y1="18" x2="21" y2="18" />
          </svg>
        </button>

        <div className="topbar-title-block">
          <div className="topbar-category">{tabInfo.category}</div>
          <div className="topbar-subtitle">{tabInfo.subtitle}</div>
        </div>
      </div>

      <div className="topbar-right">
        <div
          className="topbar-badge"
          style={{
            background: badgeBg,
            border: `1px solid ${badgeColor}`,
            color: badgeColor,
          }}
        >
          <span
            style={{
              width: '6px',
              height: '6px',
              borderRadius: '50%',
              background: badgeColor,
            }}
          />
          <span>{badgeLabel}</span>
        </div>

        <div className="topbar-clock">
          <span className="clock-digits">{timeStr}</span>
        </div>

        <button
          type="button"
          disabled={isTransitioning}
          className={`topbar-btn-sim ${isRunning ? 'btn--pause' : 'btn--resume'}`}
          onClick={onToggleSimulation}
          style={{ opacity: isTransitioning ? 0.6 : 1 }}
        >
          {isTransitioning ? '...' : isRunning ? 'Stop Feed' : 'Start Feed'}
        </button>
      </div>
    </header>
  );
}
