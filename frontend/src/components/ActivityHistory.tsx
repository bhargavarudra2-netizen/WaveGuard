// ============================================================
// ActivityHistory.tsx — Event log for state changes
// ============================================================

import type { ActivityEntry } from '../types/dashboard';
import './ActivityHistory.css';

interface ActivityHistoryProps {
  entries: ActivityEntry[];
}

/** Map a status to a colored indicator class */
function getEntryClass(status: ActivityEntry['status']): string {
  const map: Record<ActivityEntry['status'], string> = {
    OCCUPIED: 'entry--occupied',
    EMPTY: 'entry--empty',
    UNCERTAIN: 'entry--uncertain',
    MOVEMENT: 'entry--movement',
    INFO: 'entry--info',
  };
  return map[status] ?? 'entry--info';
}

function getEntryIcon(status: ActivityEntry['status']): string {
  const icons: Record<ActivityEntry['status'], string> = {
    OCCUPIED: '👤',
    EMPTY: '○',
    UNCERTAIN: '?',
    MOVEMENT: '〜',
    INFO: 'ℹ',
  };
  return icons[status] ?? 'ℹ';
}

export default function ActivityHistory({ entries }: ActivityHistoryProps) {
  return (
    <div className="wg-card activity-card">
      {/* Header */}
      <div className="card-header">
        <span className="card-label">ACTIVITY HISTORY</span>
        <span className="activity-count">{entries.length} events</span>
      </div>

      {/* Log list */}
      <div className="activity-list" role="log" aria-live="polite" aria-label="Activity log">
        {entries.length === 0 ? (
          <div className="activity-empty">No activity recorded yet.</div>
        ) : (
          entries.map((entry) => (
            <div
              key={entry.id}
              className={`activity-entry ${getEntryClass(entry.status)}`}
            >
              <span className="entry-icon" aria-hidden="true">
                {getEntryIcon(entry.status)}
              </span>
              <span className="entry-text">{entry.event}</span>
            </div>
          ))
        )}
      </div>

      {/* Footer note */}
      <p className="activity-note">
        Auto-recorded when simulation state changes. Newest events appear at the top.
      </p>
    </div>
  );
}
