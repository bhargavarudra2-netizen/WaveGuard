// ============================================================
// simulation.ts — Activity & Event helpers for WAVEGUARD
// ============================================================

import type { OccupancyStatus, ActivityEntry } from '../types/dashboard';
import type { EventRecord } from '../types/api';

export function formatTime(date: Date): string {
  return date.toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  });
}

export function formatActivityTime(date: Date): string {
  return date.toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: true,
  });
}

export function generateId(): string {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
}

export function buildOccupancyEntry(status: OccupancyStatus): ActivityEntry {
  const now = new Date();
  const timeStr = formatActivityTime(now);

  const messages: Record<OccupancyStatus, string> = {
    occupied: 'Human presence detected in monitored room',
    empty: 'Monitored room returned to empty baseline',
    uncertain: 'Presence state uncertain (not calibrated or stream disrupted)',
  };

  return {
    id: generateId(),
    timestamp: now,
    event: `${timeStr} — ${messages[status]}`,
    status,
    severity: status === 'occupied' ? 'HIGH' : status === 'uncertain' ? 'MED' : 'INFO',
  };
}

export function buildMovementEntry(detected: boolean): ActivityEntry {
  const now = new Date();
  const timeStr = formatActivityTime(now);

  return {
    id: generateId(),
    timestamp: now,
    event: `${timeStr} — ${detected ? 'Motion activated' : 'Motion inactive'}`,
    status: detected ? 'active' : 'inactive',
    severity: detected ? 'MED' : 'INFO',
  };
}

export function buildEventRecordEntry(event: EventRecord): ActivityEntry {
  const date = new Date(event.timestamp);
  const validDate = Number.isNaN(date.getTime()) ? new Date() : date;
  const timeStr = formatActivityTime(validDate);

  let status: ActivityEntry['status'] = 'info';
  let severity: ActivityEntry['severity'] = 'INFO';

  if (event.event_type === 'occupancy_changed') {
    const cur = (event.metadata?.current as string) || '';
    if (cur === 'occupied') {
      status = 'occupied';
      severity = 'HIGH';
    } else {
      status = 'empty';
      severity = 'INFO';
    }
  } else if (event.event_type === 'motion_started') {
    status = 'active';
    severity = 'MED';
  } else if (event.event_type === 'motion_stopped') {
    status = 'inactive';
    severity = 'INFO';
  } else if (event.event_type === 'data_stream_stale') {
    status = 'stale';
    severity = 'HIGH';
  } else if (event.event_type === 'data_stream_recovered') {
    status = 'recovered';
    severity = 'INFO';
  } else if (event.event_type === 'device_disconnected') {
    status = 'disconnected';
    severity = 'HIGH';
  } else if (event.event_type === 'replay_started') {
    status = 'replay_started';
    severity = 'INFO';
  } else if (event.event_type === 'replay_stopped') {
    status = 'replay_stopped';
    severity = 'INFO';
  }

  return {
    id: event.id ? String(event.id) : generateId(),
    timestamp: validDate,
    event: `${timeStr} — ${event.description}`,
    status,
    severity,
  };
}

export function buildStartupEntry(): ActivityEntry {
  const now = new Date();
  const timeStr = formatActivityTime(now);
  return {
    id: generateId(),
    timestamp: now,
    event: `${timeStr} — WAVEGUARD Observatory initialized`,
    status: 'info',
    severity: 'INFO',
  };
}

export const MAX_ACTIVITY_ENTRIES = 60;
export const MAX_SIGNAL_POINTS = 60;
