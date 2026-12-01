// ============================================================
// types/api.ts — WAVEGUARD Backend Contract Types
// Source of truth: backend/app/models/schemas.py & API_CONTRACT.md
// ============================================================

export type OccupancyState = 'occupied' | 'empty' | 'uncertain';
export type MotionState = 'active' | 'inactive' | 'unknown';
export type PresenceState = 'PRESENT' | 'ABSENT' | 'UNKNOWN';
export type MotionLabel = 'ACTIVE' | 'INACTIVE' | 'UNKNOWN';

export type DeviceConnectionStatus =
  | 'connected'
  | 'connecting'
  | 'disconnected'
  | 'simulated'
  | 'replay'
  | 'stale';

export type DataSourceType = 'simulated' | 'hardware' | 'replay';
export type DetectionEngineStatus = 'active' | 'idle' | 'stopped';

export interface HmsTelemetry {
  ts_ms: number;
  host_received_at: string;
  peer: string;
  mac: string;
  motion_status: boolean;
  motion_state: number;
  jitter_value: number;
  wander_value: number;
  presence_ready: boolean;
  presence_wander_average: number;
  presence_someone_threshold: number;
  presence_someone_status: boolean;
  train_wander_threshold: number;
  train_jitter_threshold: number;
  train_thresholds_valid: boolean;
  train_status: number;
  train_status_name: string;
  train_last_action: number;
  train_last_action_name: string;
  train_sample_count: number;
  train_background_count: number;
  train_background_avg: number;
  train_last_basis_wander: number;
  smooth_scaled: number;
  enter_level_scaled: number;
  exit_level_scaled: number;
  state: number;
  state_name: string;
  init_stage: number;
  init_stage_name: string;
}

export interface SystemStatusResponse {
  backend_status: string;
  device_connection_status: DeviceConnectionStatus;
  data_source: DataSourceType;
  detection_engine_status: DetectionEngineStatus;
  uptime_seconds: number;
  started_at: string;
  data_stale: boolean;
  last_packet_received_at: string | null;
  seconds_since_last_packet: number | null;
  source_mode?: DataSourceType | null;
  serial_port?: string | null;
  baudrate?: number | null;
  replay_file?: string | null;
  replay_speed?: number | null;
  replay_state?: string | null;
  replay_index?: number | null;
  replay_total?: number | null;
  last_error?: string | null;
}

export interface DetectionDetails {
  reason?: string;
  smoothed_variance?: number;
  motion_threshold?: number;
  occupancy_threshold?: number;
  seconds_since_last_packet?: number;
  firmware_state_name?: string;
  init_stage_name?: string;
  jitter_value?: number;
  wander_value?: number;
  smooth_scaled?: number;
  enter_level_scaled?: number;
  exit_level_scaled?: number;
  train_thresholds_valid?: boolean;
  train_status_name?: string;
  train_sample_count?: number;
  presence_ready?: boolean;
  ts_ms?: number;
  mac?: string;
  peer?: string;
  [key: string]: unknown;
}

export interface DetectionCurrentResponse {
  occupancy: OccupancyState;
  motion: MotionState;
  motion_state?: MotionLabel;
  presence_state?: PresenceState;
  confidence: number | null;
  timestamp: string;
  is_simulated: boolean;
  data_source?: DataSourceType;
  details: DetectionDetails | null;
}

export interface DetectionRecord {
  id?: number | null;
  timestamp: string;
  occupancy: OccupancyState;
  motion: MotionState;
  confidence: number | null;
  is_simulated: boolean;
}

export interface DetectionHistoryResponse {
  records: DetectionRecord[];
  total: number;
}

export interface CsiFeatures {
  mean_amplitude: number;
  variance: number;
  dynamic_ratio: number;
  subcarrier_count: number;
}

export interface SignalInfoResponse {
  rssi: number | null;
  packet_rate_hz: number;
  csi_features: CsiFeatures | null;
  hms_telemetry?: HmsTelemetry | null;
  timestamp: string;
  data_source: DataSourceType;
  is_simulated: boolean;
}

export type EventType =
  | 'motion_started'
  | 'motion_stopped'
  | 'occupancy_changed'
  | 'device_connected'
  | 'device_disconnected'
  | 'data_stream_stale'
  | 'data_stream_recovered'
  | 'replay_started'
  | 'replay_stopped';

export interface EventRecord {
  id?: number | null;
  event_type: EventType | string;
  description: string;
  timestamp: string;
  metadata?: Record<string, unknown> | null;
}

export interface EventsResponse {
  events: EventRecord[];
  total: number;
}

export interface ModelMetricsResponse {
  model_name: string;
  status: string;
  evaluation_data_available: boolean;
  metrics: Record<string, unknown> | null;
  note: string;
}

export interface DeviceInfoResponse {
  device_id: string;
  name: string;
  connection_status: string;
  firmware_version: string | null;
  data_source: DataSourceType | string;
  mac_address: string | null;
  channel: number | null;
  peer?: string | null;
  port?: string | null;
  baudrate?: number | null;
  target?: string | null;
}

export interface SystemControlResponse {
  status: string;
  message: string;
  data_source: string;
  engine_running: boolean;
  device_connection_status?: string | null;
  last_error?: string | null;
}

export type SimulationMode = 'empty' | 'stationary' | 'movement' | 'cycle';

export interface SimulationScenarioResponse {
  status: string;
  message: string;
  mode?: SimulationMode;
}

export interface SourceSwitchRequest {
  source: DataSourceType;
  serial_port?: string | null;
  baudrate?: number | null;
  replay_file?: string | null;
  replay_speed?: number;
  replay_loop?: boolean;
  auto_start?: boolean;
}

export interface SourceSwitchResponse {
  status: string;
  message: string;
  data_source: DataSourceType;
  device_connection_status: DeviceConnectionStatus;
  engine_running: boolean;
  last_error?: string | null;
}

export interface SerialPortInfo {
  device: string;
  description: string | null;
  hwid: string | null;
  manufacturer: string | null;
  vid: string | null;
  pid: string | null;
}

export interface SerialPortsResponse {
  ports: SerialPortInfo[];
  total: number;
}

export interface ReplayFileInfo {
  name: string;
  path: string;
  size_bytes: number;
}

export interface ReplayFilesResponse {
  files: ReplayFileInfo[];
  total: number;
}

export interface WebSocketInitialStateData {
  system?: SystemStatusResponse;
  detection?: DetectionCurrentResponse;
  signal?: SignalInfoResponse;
}

export interface WebSocketLiveUpdateData {
  detection?: DetectionCurrentResponse;
  signal?: SignalInfoResponse;
  system?: SystemStatusResponse;
}

export interface WebSocketMessage<T = unknown> {
  type: 'initial_state' | 'live_update' | 'event' | 'pong' | string;
  timestamp: string;
  data: T;
}
