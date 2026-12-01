// ============================================================
// ActivityHistoryView.tsx — Event Ledger View
// ============================================================

import { useState } from 'react';
import type { ActivityEntry } from '../../types/dashboard';
import './Views.css';

interface ActivityHistoryViewProps {
  entries: ActivityEntry[];
}

export default function ActivityHistoryView({ entries }: ActivityHistoryViewProps) {
  const [filter, setFilter] = useState<'ALL' | 'MOTION' | 'STALE' | 'REPLAY' | 'DEVICE'>('ALL');

  const filtered = entries.filter((e) => {
    if (filter === 'ALL') return true;
    if (filter === 'MOTION') return e.status === 'active' || e.status === 'inactive';
    if (filter === 'STALE') return e.status === 'stale' || e.status === 'recovered';
    if (filter === 'REPLAY') return e.status === 'replay_started' || e.status === 'replay_stopped';
    if (filter === 'DEVICE') return e.status === 'disconnected' || e.status === 'info';
    return true;
  });

  return (
    <div className="view-page">
      <div className="view-header">
        <div>
          <span className="view-tag">AUDIT LOG &amp; TELEMETRY EVENTS</span>
          <h2 className="view-title">Activity History &amp; Event Log</h2>
        </div>
        <div className="filter-pill-group">
          {(['ALL', 'MOTION', 'STALE', 'REPLAY', 'DEVICE'] as const).map((f) => (
            <button
              key={f}
              type="button"
              className={`filter-btn ${filter === f ? 'filter-btn--active' : ''}`}
              onClick={() => setFilter(f)}
            >
              {f}
            </button>
          ))}
        </div>
      </div>

      <div className="view-card-full history-table-card">
        <table className="history-table">
          <thead>
            <tr>
              <th>EVENT STATUS</th>
              <th>EVENT DESCRIPTION</th>
              <th>TIMESTAMP</th>
              <th>SEVERITY</th>
            </tr>
          </thead>
          <tbody>
            {filtered.length === 0 ? (
              <tr>
                <td colSpan={4} style={{ textAlign: 'center', color: '#607282', padding: '24px' }}>
                  No matching event records recorded yet.
                </td>
              </tr>
            ) : (
              filtered.map((item) => (
                <tr key={item.id}>
                  <td>
                    <span className={`status-badge status-badge--${item.status.toLowerCase()}`}>
                      {item.status.toUpperCase()}
                    </span>
                  </td>
                  <td className="event-desc">{item.event}</td>
                  <td className="mono-sub">{item.timestamp.toLocaleTimeString()}</td>
                  <td>
                    <span className="severity-indicator">{item.severity || 'INFO'}</span>
                  </td>
                </tr>
              ))
            )}
          </tbody>
        </table>
      </div>
    </div>
  );
}
