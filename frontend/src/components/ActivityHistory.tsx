// ============================================================
// ActivityHistory.tsx — Compact Event Log Card
// ============================================================

import type { ActivityEntry } from '../types/dashboard';
import './ActivityHistory.css';

interface ActivityHistoryProps {
  entries: ActivityEntry[];
}

function getEntryClass(status: ActivityEntry['status']): string {
  const map: Record<ActivityEntry['status'], string> = {
    occupied: 'entry--occupied',
    empty: 'entry--empty',
    uncertain: 'entry--uncertain',
    active: 'entry--movement',
    inactive: 'entry--info',
    stale: 'entry--uncertain',
    recovered: 'entry--info',
    disconnected: 'entry--uncertain',
    replay_started: 'entry--info',
    replay_stopped: 'entry--info',
    info: 'entry--info',
  };
  return map[status] ?? 'entry--info';
}

function getEntryIcon(status: ActivityEntry['status']): string {
  const icons: Record<ActivityEntry['status'], string> = {
    occupied: '👤',
    empty: '○',
    uncertain: '?',
    active: '〜',
    inactive: '—',
    stale: '⚠️',
    recovered: '✓',
    disconnected: '✕',
    replay_started: '▶',
    replay_stopped: '■',
    info: 'ℹ',
  };
  return icons[status] ?? 'ℹ';
}

export default function ActivityHistory({ entries }: ActivityHistoryProps) {
  return (
    <div className="wg-card activity-card">
      <div className="card-header">
        <span className="card-label">ACTIVITY HISTORY</span>
        <span className="activity-count">{entries.length} events</span>
      </div>

      <div className="activity-list" role="log" aria-live="polite" aria-label="Activity log">
        {entries.length === 0 ? (
          <div className="activity-empty">No activity recorded yet.</div>
        ) : (
          entries.map((entry) => (
            <div key={entry.id} className={`activity-entry ${getEntryClass(entry.status)}`}>
              <span className="entry-icon" aria-hidden="true">
                {getEntryIcon(entry.status)}
              </span>
              <span className="entry-text">{entry.event}</span>
            </div>
          ))
        )}
      </div>

      <p className="activity-note">
        Auto-recorded on motion, device, replay, and watchdog events. Newest events appear first.
      </p>
    </div>
  );
}
