// ============================================================
// ActivityHistoryView.tsx — Dedicated Event Log View
// ============================================================

import { useState } from 'react';
import type { ActivityEntry } from '../../types/dashboard';
import './Views.css';

interface ActivityHistoryViewProps {
  entries: ActivityEntry[];
}

export default function ActivityHistoryView({ entries }: ActivityHistoryViewProps) {
  const [filter, setFilter] = useState<'ALL' | 'OCCUPIED' | 'EMPTY' | 'MOVEMENT'>('ALL');

  const filtered = entries.filter((e) => {
    if (filter === 'ALL') return true;
    return e.status === filter;
  });

  return (
    <div className="view-page">
      <div className="view-header">
        <div>
          <span className="view-tag">SECURITY AUDIT &amp; TELEMETRY</span>
          <h2 className="view-title">Activity History &amp; Event Log</h2>
        </div>
        <div className="filter-pill-group">
          {(['ALL', 'OCCUPIED', 'EMPTY', 'MOVEMENT'] as const).map((f) => (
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
              <th>STATUS</th>
              <th>EVENT DESCRIPTION</th>
              <th>TIMESTAMP</th>
              <th>SEVERITY</th>
            </tr>
          </thead>
          <tbody>
            {filtered.map((item) => (
              <tr key={item.id}>
                <td>
                  <span className={`status-badge status-badge--${item.status.toLowerCase()}`}>
                    {item.status}
                  </span>
                </td>
                <td className="event-desc">{item.event}</td>
                <td className="mono-sub">{item.timestamp.toLocaleTimeString()}</td>
                <td>
                  <span className="severity-indicator">
                    {item.status === 'OCCUPIED' ? 'HIGH' : item.status === 'MOVEMENT' ? 'MED' : 'INFO'}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
