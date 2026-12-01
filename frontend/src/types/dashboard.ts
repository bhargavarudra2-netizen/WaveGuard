// ============================================================
// dashboard.ts — TypeScript type definitions for WAVEGUARD
// Aligned with backend/API_CONTRACT.md & HMS telemetry
// ============================================================

import type {
  OccupancyState,
  MotionState,
  MotionLabel,
  PresenceState,
  DeviceConnectionStatus,
  DataSourceType,
  DetectionEngineStatus,
  DetectionDetails,
  HmsTelemetry,
} from './api';

export type ActiveTab =
  | 'command'
  | 'observatory'
  | 'monitoring'
  | 'history'
  | 'analytics'
  | 'assistant'
  | 'settings'
  | 'docs';

export type OccupancyStatus = OccupancyState;
export type MotionStatus = MotionState;

export type DetailedDetectionState =
  | 'empty'
  | 'occupied_stationary'
  | 'occupied_moving'
  | 'uncertain';

/** Represents a single telemetry point (either HMS or simulated CSI) */
export interface SignalDataPoint {
  time: string;
  timestamp: string;
  dataSource: DataSourceType;
  isSimulated: boolean;
  packetRate: number;
  // CSI Simulator fields (null when running HMS)
  amplitude: number | null;
  variance: number | null;
  dynamicRatio: number | null;
  subcarrierCount: number | null;
  strength: number | null; // RSSI dBm
  // HMS Telemetry fields (null when running synthetic CSI simulator)
  jitterValue: number | null;
  wanderValue: number | null;
  smoothScaled: number | null;
  enterLevelScaled: number | null;
  exitLevelScaled: number | null;
}

/** Core detection payload */
export interface DetectionPayload {
  occupancy: OccupancyState;
  motion: MotionState;
  motion_state: MotionLabel;
  presence_state: PresenceState;
  confidence: number | null;
  timestamp: string;
  is_simulated: boolean;
  data_source: DataSourceType;
  details: DetectionDetails | null;
  presence: boolean;
  movement: boolean;
  signal: number | null;
  variance: number | null;
  state: DetailedDetectionState;
}

/** One entry in the activity history log */
export interface ActivityEntry {
  id: string;
  timestamp: Date;
  event: string;
  status:
    | 'occupied'
    | 'empty'
    | 'uncertain'
    | 'active'
    | 'inactive'
    | 'stale'
    | 'recovered'
    | 'disconnected'
    | 'replay_started'
    | 'replay_stopped'
    | 'info';
  severity?: 'HIGH' | 'MED' | 'INFO';
}

/** Hardware / connection status */
export interface SystemInfo {
  backend_status: string;
  device_connection_status: DeviceConnectionStatus;
  data_source: DataSourceType;
  detection_engine_status: DetectionEngineStatus;
  uptime_seconds: number;
  started_at: string;
  data_stale: boolean;
  last_packet_received_at: string | null;
  seconds_since_last_packet: number | null;
  backendConnected: boolean;
  serial_port?: string | null;
  baudrate?: number | null;
  replay_file?: string | null;
  replay_speed?: number | null;
  replay_state?: string | null;
  replay_index?: number | null;
  replay_total?: number | null;
  last_error?: string | null;
  latestHms?: HmsTelemetry | null;
}
