// ============================================================
// Header.tsx — Compact Topbar for WAVEGUARD Observatory
// ============================================================

import { useEffect, useState } from 'react';
import type { ActiveTab } from '../types/dashboard';
import './Header.css';

interface HeaderProps {
  activeTab: ActiveTab;
  isRunning: boolean;
  onToggleSimulation: () => void;
  onOpenMobileSidebar: () => void;
}

const TAB_TITLES: Record<ActiveTab, { category: string; subtitle: string }> = {
  command: {
    category: 'COMMAND CENTER',
    subtitle: 'Presence intelligence, without cameras',
  },
  observatory: {
    category: 'SIGNAL OBSERVATORY',
    subtitle: '64-subcarrier spectral channel state visualization',
  },
  monitoring: {
    category: 'ROOM MONITORING',
    subtitle: 'High-sensitivity spatial occupancy & human movement',
  },
  history: {
    category: 'ACTIVITY HISTORY',
    subtitle: 'Immutable chronological event ledger & transitions',
  },
  analytics: {
    category: 'ANALYTICS',
    subtitle: 'Statistical signal variance, Doppler & DSR metrics',
  },
  assistant: {
    category: 'CLAUDE ASSISTANT',
    subtitle: 'AI-assisted CSI signal interpretation & queries',
  },
  settings: {
    category: 'SYSTEM SETTINGS',
    subtitle: 'ESP32-S3 hardware & backend REST endpoint configuration',
  },
  docs: {
    category: 'DOCUMENTATION',
    subtitle: 'WiFi CSI physical layer theory & ESP-CSI reference',
  },
};

export default function Header({
  activeTab,
  isRunning,
  onToggleSimulation,
  onOpenMobileSidebar,
}: HeaderProps) {
  const [now, setNow] = useState(new Date());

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

  return (
    <header className="topbar-root">
      {/* Mobile Hamburger toggle */}
      <button
        type="button"
        className="mobile-menu-btn"
        onClick={onOpenMobileSidebar}
        aria-label="Open Navigation Menu"
      >
        <svg width="20" height="20" viewBox="0 0 24 24" fill="none" stroke="#00d4ff" strokeWidth="2" strokeLinecap="round">
          <line x1="3" y1="6" x2="21" y2="6" />
          <line x1="3" y1="12" x2="21" y2="12" />
          <line x1="3" y1="18" x2="21" y2="18" />
        </svg>
      </button>

      {/* Header title block */}
      <div className="topbar-title-block">
        <div className="topbar-category">{tabInfo.category}</div>
        <div className="topbar-subtitle">{tabInfo.subtitle}</div>
      </div>

      {/* Header controls & clock right */}
      <div className="topbar-right">
        <div className="topbar-badge topbar-badge--online">
          <span className="dot-green-pulse" />
          <span>ONLINE</span>
        </div>

        <div className="topbar-clock">
          <span className="clock-digits">{timeStr}</span>
        </div>

        <button
          type="button"
          className={`topbar-btn-sim ${isRunning ? 'btn--pause' : 'btn--resume'}`}
          onClick={onToggleSimulation}
          title={isRunning ? 'Pause simulation stream' : 'Resume simulation stream'}
        >
          {isRunning ? '⏸ Pause' : '▶ Resume'}
        </button>
      </div>
    </header>
  );
}
