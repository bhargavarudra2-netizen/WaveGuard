// ============================================================
// simulation.ts — Simulation engine for WAVEGUARD Observatory
// ============================================================
// All "data" in this file is SIMULATED for demonstration.
// No real ESP32 device is connected. No real humans are detected.
// This module is intentionally separate from UI components so
// it can be replaced later with real API / WebSocket calls.
// ============================================================

import type {
  OccupancyStatus,
  SignalDataPoint,
  DetectionPayload,
  ActivityEntry,
  DetailedDetectionState,
} from '../types/dashboard';

/** Format a Date object as HH:MM:SS */
export function formatTime(date: Date): string {
  return date.toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: false,
  });
}

/** Format a Date object as a readable string for the activity log */
export function formatActivityTime(date: Date): string {
  return date.toLocaleTimeString('en-US', {
    hour: '2-digit',
    minute: '2-digit',
    second: '2-digit',
    hour12: true,
  });
}

/** Generate a unique ID for activity entries */
export function generateId(): string {
  return `${Date.now()}-${Math.random().toString(36).slice(2, 7)}`;
}

/**
 * Generate one new CSI waveform data point.
 * Values are normalized to the 0.20 – 0.85 scale to match
 * the scientific observatory visual reference.
 */
let simStep = 0;

export function generateSignalPoint(
  occupancy: OccupancyStatus,
  prevAmplitude: number
): SignalDataPoint {
  const now = new Date();
  simStep += 1;

  // Base undulating carrier wave (simulating multipath standing wave)
  const carrier = Math.sin(simStep * 0.25) * 0.10;

  let baseAmp = 0.48;
  let jitter = 0.02;

  if (occupancy === 'OCCUPIED') {
    // Human body interference adds fluctuation
    baseAmp = 0.54;
    jitter = 0.08;
  } else if (occupancy === 'EMPTY') {
    // Static room has very low noise variation
    baseAmp = 0.44;
    jitter = 0.015;
  } else {
    baseAmp = 0.50;
    jitter = 0.05;
  }

  const rawTarget = baseAmp + carrier + (Math.random() - 0.5) * jitter * 2;
  // Bound within 0.25 to 0.78 for clean chart margins
  const boundedTarget = Math.max(0.28, Math.min(0.78, rawTarget));
  const amplitude = prevAmplitude > 0 ? (prevAmplitude * 0.65 + boundedTarget * 0.35) : boundedTarget;

  // Realistic RSSI (dBm)
  const strength = -50.5 + (occupancy === 'OCCUPIED' ? (Math.random() - 0.5) * 3 : (Math.random() - 0.5) * 0.8);

  return {
    time: formatTime(now),
    amplitude: parseFloat(amplitude.toFixed(3)),
    strength: parseFloat(strength.toFixed(1)),
  };
}

/**
 * Generate a full simulated DetectionPayload.
 * Confidence values are computed from the occupancy state.
 */
export function generateDetectionPayload(
  occupancy: OccupancyStatus,
  prevConfidence: number
): DetectionPayload {
  let presence: boolean;
  let movement: boolean;
  let detailedState: DetailedDetectionState;
  let targetConfidence: number;

  if (occupancy === 'OCCUPIED') {
    presence = true;
    // 40% chance of movement when occupied
    movement = Math.random() > 0.6;
    detailedState = movement ? 'OCCUPIED_MOVING' : 'OCCUPIED_STATIONARY';
    targetConfidence = 0.88 + Math.random() * 0.08; // 88–96%
  } else if (occupancy === 'EMPTY') {
    presence = false;
    movement = false;
    detailedState = 'EMPTY';
    targetConfidence = 0.92 + Math.random() * 0.06; // 92–98%
  } else {
    // UNCERTAIN
    presence = Math.random() > 0.5;
    movement = Math.random() > 0.7;
    detailedState = 'EMPTY';
    targetConfidence = 0.55 + Math.random() * 0.20; // 55–75%
  }

  const confidence = prevConfidence * 0.6 + targetConfidence * 0.4;
  const variance = occupancy === 'OCCUPIED' ? (movement ? 14.2 : 0.42) : 0.18;

  return {
    presence,
    movement,
    confidence: parseFloat(confidence.toFixed(3)),
    mode: 'demo',
    signal: parseFloat((-50.5 + (Math.random() - 0.5) * 1.5).toFixed(1)),
    state: detailedState,
    variance: parseFloat(variance.toFixed(2)),
  };
}

/**
 * Decide whether the occupancy state should change this tick.
 * Rare transitions to keep the dashboard stable and realistic.
 */
export function maybeTransitionOccupancy(
  current: OccupancyStatus
): OccupancyStatus {
  const roll = Math.random();

  if (current === 'EMPTY') {
    if (roll < 0.02) return 'OCCUPIED';
    if (roll < 0.03) return 'UNCERTAIN';
  } else if (current === 'OCCUPIED') {
    if (roll < 0.02) return 'EMPTY';
    if (roll < 0.03) return 'UNCERTAIN';
  } else {
    if (roll < 0.10) return 'OCCUPIED';
    if (roll < 0.20) return 'EMPTY';
  }

  return current;
}

/** Build activity entries */
export function buildOccupancyEntry(status: OccupancyStatus): ActivityEntry {
  const now = new Date();
  const timeStr = formatActivityTime(now);

  const messages: Record<OccupancyStatus, string> = {
    OCCUPIED: `Room became occupied`,
    EMPTY: `Room became empty`,
    UNCERTAIN: `Detection state became uncertain`,
  };

  return {
    id: generateId(),
    timestamp: now,
    event: `${timeStr} — ${messages[status]}`,
    status,
  };
}

export function buildMovementEntry(detected: boolean): ActivityEntry {
  const now = new Date();
  const timeStr = formatActivityTime(now);

  return {
    id: generateId(),
    timestamp: now,
    event: `${timeStr} — ${detected ? 'Movement detected' : 'Movement ceased'}`,
    status: 'MOVEMENT',
  };
}

export function buildStartupEntry(): ActivityEntry {
  const now = new Date();
  const timeStr = formatActivityTime(now);
  return {
    id: generateId(),
    timestamp: now,
    event: `${timeStr} — WAVEGUARD Observatory initialized (DEMO MODE)`,
    status: 'INFO',
  };
}

export const MAX_ACTIVITY_ENTRIES = 25;
export const MAX_SIGNAL_POINTS = 35;
