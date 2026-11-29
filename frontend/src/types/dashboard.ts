// ============================================================
// dashboard.ts — TypeScript type definitions for WAVEGUARD
// ============================================================

/** The navigation tabs matching the reference observatory UI */
export type ActiveTab =
  | 'command'
  | 'observatory'
  | 'monitoring'
  | 'history'
  | 'analytics'
  | 'assistant'
  | 'settings'
  | 'docs';

/** The three possible room states */
export type OccupancyStatus = 'OCCUPIED' | 'EMPTY' | 'UNCERTAIN';

/** Detailed detection states separating presence and motion */
export type DetailedDetectionState = 'EMPTY' | 'OCCUPIED_STATIONARY' | 'OCCUPIED_MOVING';

/** Represents a single CSI waveform data point rendered on the chart */
export interface SignalDataPoint {
  time: string;      // e.g. "12:00:01"
  amplitude: number; // simulated CSI amplitude value (normalized 0.2 - 0.85)
  rawAmplitude?: number; // raw magnitude
  strength: number;  // simulated signal strength (dBm-like)
}

/** Core detection payload — mirrors future ESP32 backend JSON */
export interface DetectionPayload {
  presence: boolean;    // true = human detected
  movement: boolean;    // true = movement detected
  confidence: number;   // 0.0 – 1.0
  mode: 'demo' | 'live'; // 'demo' for simulation, 'live' for real hardware
  signal: number;       // simulated signal value
  state?: DetailedDetectionState;
  variance?: number;
}

/** One entry in the activity history log */
export interface ActivityEntry {
  id: string;           // unique key
  timestamp: Date;      // when it happened
  event: string;        // human-readable description
  status: OccupancyStatus | 'MOVEMENT' | 'INFO';
}

/** Overall dashboard state consumed by all components */
export interface DashboardState {
  occupancy: OccupancyStatus;
  detection: DetectionPayload;
  signalHistory: SignalDataPoint[];
  activityLog: ActivityEntry[];
  isRunning: boolean;   // whether the simulation is active
  lastUpdated: Date;
}

/** Hardware / connection status shown in SystemStatus component */
export interface SystemInfo {
  appStatus: 'ONLINE' | 'OFFLINE';
  operatingMode: 'DEMO' | 'LIVE';
  esp32Connected: boolean;
  backendConnected: boolean;
  dataSource: 'SIMULATED' | 'LIVE';
}
