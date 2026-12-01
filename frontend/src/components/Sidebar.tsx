// ============================================================
// Sidebar.tsx — Left navigation sidebar for WAVEGUARD Observatory
// ============================================================

import type { ActiveTab } from '../types/dashboard';
import type { DataSourceType } from '../types/api';
import waveguardShield from '../assets/waveguard-shield.png';
import './Sidebar.css';

interface SidebarProps {
  activeTab: ActiveTab;
  onSelectTab: (tab: ActiveTab) => void;
  isOpenMobile: boolean;
  onCloseMobile: () => void;
  isCollapsed?: boolean;
  onToggleCollapse?: () => void;
  dataSource: DataSourceType;
  isOnline?: boolean;
  dataStale?: boolean;
}

interface NavItem {
  id: ActiveTab;
  label: string;
  icon: React.ReactNode;
}

export default function Sidebar({
  activeTab,
  onSelectTab,
  isOpenMobile,
  onCloseMobile,
  isCollapsed = false,
  onToggleCollapse,
  dataSource,
  isOnline = true,
  dataStale = false,
}: SidebarProps) {
  const navItems: NavItem[] = [
    {
      id: 'command',
      label: 'Command Center',
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="12" cy="12" r="9" />
          <path d="M12 3v4" />
          <path d="M12 17v4" />
          <path d="M3 12h4" />
          <path d="M17 12h4" />
          <circle cx="12" cy="12" r="3" fill="currentColor" fillOpacity="0.2" />
        </svg>
      ),
    },
    {
      id: 'observatory',
      label: 'Signal Observatory',
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <path d="M4.9 19.1C1 15.2 1 8.8 4.9 4.9" />
          <path d="M7.8 16.2c-2.3-2.3-2.3-6.1 0-8.5" />
          <circle cx="12" cy="12" r="2" fill="currentColor" />
          <path d="M16.2 7.8c2.3 2.3 2.3 6.1 0 8.5" />
          <path d="M19.1 4.9C23 8.8 23 15.2 19.1 19.1" />
        </svg>
      ),
    },
    {
      id: 'monitoring',
      label: 'Room Monitoring',
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <rect x="3" y="3" width="18" height="18" rx="2" />
          <circle cx="9" cy="9" r="2" />
          <path d="M15 15h.01" />
          <path d="M15 9h.01" />
          <path d="M9 15h.01" />
        </svg>
      ),
    },
    {
      id: 'history',
      label: 'Activity History',
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <polyline points="22 12 18 12 15 21 9 3 6 12 2 12" />
        </svg>
      ),
    },
    {
      id: 'analytics',
      label: 'Analytics',
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <line x1="18" y1="20" x2="18" y2="10" />
          <line x1="12" y1="20" x2="12" y2="4" />
          <line x1="6" y1="20" x2="6" y2="14" />
        </svg>
      ),
    },
    {
      id: 'assistant',
      label: 'Claude Assistant',
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <path d="M12 2l2.4 6.6L21 11l-6.6 2.4L12 20l-2.4-6.6L3 11l6.6-2.4L12 2z" />
        </svg>
      ),
    },
    {
      id: 'settings',
      label: 'System Settings',
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <circle cx="12" cy="12" r="3" />
          <path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 1 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 1 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 1 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9a1.65 1.65 0 0 0 1.51 1H21a2 2 0 1 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" />
        </svg>
      ),
    },
    {
      id: 'docs',
      label: 'Documentation',
      icon: (
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="1.8" strokeLinecap="round" strokeLinejoin="round">
          <path d="M4 19.5A2.5 2.5 0 0 1 6.5 17H20" />
          <path d="M6.5 2H20v20H6.5A2.5 2.5 0 0 1 4 19.5v-15A2.5 2.5 0 0 1 6.5 2z" />
        </svg>
      ),
    },
  ];

  const sourceLabel =
    dataSource === 'hardware'
      ? 'HARDWARE / LIVE'
      : dataSource === 'replay'
      ? 'REPLAY (HMS)'
      : 'SIMULATED';

  return (
    <>
      {isOpenMobile && <div className="sidebar-backdrop" onClick={onCloseMobile} />}

      <aside
        className={`wg-sidebar ${isCollapsed ? 'wg-sidebar--collapsed' : ''} ${isOpenMobile ? 'sidebar--open-mobile' : ''}`}
        aria-label="Sidebar Navigation"
      >
        <div
          className="sidebar-brand"
          onClick={onToggleCollapse}
          title={isCollapsed ? 'Click to expand sidebar' : 'Click to collapse sidebar'}
          style={{ cursor: 'pointer' }}
        >
          <div className="sidebar-logo-container" title="WAVEGUARD — WiFi CSI & HMS Observatory">
            <img src={waveguardShield} alt="Official WAVEGUARD Shield Logo" className="sidebar-shield-logo" />
          </div>

          {!isCollapsed && (
            <div className="sidebar-brand-text">
              <div className="sidebar-brand-title">WAVEGUARD</div>
              <div className="sidebar-brand-sub">CSI Observatory</div>
            </div>
          )}
        </div>

        <div className="sidebar-pill-wrap">
          <div className="sidebar-sim-badge" title={`Active Source: ${sourceLabel}`}>
            <span
              className="sim-dot"
              style={{ background: dataSource === 'hardware' ? '#00E5A0' : '#168BFF' }}
            />
            {!isCollapsed && <span>{sourceLabel}</span>}
          </div>
        </div>

        <nav className="sidebar-nav" aria-label="Observatory Navigation">
          {navItems.map((item) => {
            const isActive = activeTab === item.id;
            return (
              <button
                key={item.id}
                type="button"
                className={`sidebar-nav-item ${isActive ? 'sidebar-nav-item--active' : ''}`}
                onClick={() => {
                  onSelectTab(item.id);
                  onCloseMobile();
                }}
                title={isCollapsed ? item.label : undefined}
                aria-label={item.label}
              >
                <span className="nav-item-icon">{item.icon}</span>
                {!isCollapsed && <span className="nav-item-label">{item.label}</span>}
              </button>
            );
          })}
        </nav>

        <div className="sidebar-footer">
          <div
            className="sidebar-backend-status"
            title={dataStale ? 'Watchdog: Stream Stale' : isOnline ? 'Backend Online (Port 8000)' : 'Backend Disconnected'}
          >
            <span
              style={{
                width: '8px',
                height: '8px',
                borderRadius: '50%',
                backgroundColor: dataStale ? '#FF9800' : isOnline ? '#00E5A0' : '#FF4545',
                display: 'inline-block',
                marginRight: '6px',
              }}
            />
            {!isCollapsed && (
              <span className="backend-text">
                {dataStale ? 'Stream Stale' : isOnline ? 'Backend online' : 'Offline'}
              </span>
            )}
          </div>
          {!isCollapsed && <div className="sidebar-build-info">HMS + CSI Integration</div>}
        </div>
      </aside>
    </>
  );
}
