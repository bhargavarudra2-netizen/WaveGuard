from enum import Enum
from typing import Dict, Any, List, Optional
from pydantic import BaseModel, Field


class OccupancyState(str, Enum):
    OCCUPIED = "occupied"
    EMPTY = "empty"
    UNCERTAIN = "uncertain"


class MotionState(str, Enum):
    ACTIVE = "active"
    INACTIVE = "inactive"
    UNKNOWN = "unknown"


class PresenceState(str, Enum):
    PRESENT = "PRESENT"
    ABSENT = "ABSENT"
    UNKNOWN = "UNKNOWN"


class MotionLabel(str, Enum):
    ACTIVE = "ACTIVE"
    INACTIVE = "INACTIVE"
    UNKNOWN = "UNKNOWN"


class SourceMode(str, Enum):
    SIMULATED = "simulated"
    HARDWARE = "hardware"
    REPLAY = "replay"


class HmsTelemetry(BaseModel):
    ts_ms: int
    host_received_at: str
    peer: str
    mac: str
    motion_status: bool
    motion_state: int
    jitter_value: float
    wander_value: float
    presence_ready: bool
    presence_wander_average: float
    presence_someone_threshold: float
    presence_someone_status: bool
    train_wander_threshold: float
    train_jitter_threshold: float
    train_thresholds_valid: bool
    train_status: int
    train_status_name: str
    train_last_action: int
    train_last_action_name: str
    train_sample_count: int
    train_background_count: int
    train_background_avg: float
    train_last_basis_wander: float
    smooth_scaled: int
    enter_level_scaled: int
    exit_level_scaled: int
    state: int
    state_name: str
    init_stage: int
    init_stage_name: str


class SystemStatus(BaseModel):
    backend_status: str = Field(..., description="'running' or 'stopped'")
    device_connection_status: str = Field(
        ...,
        description="'connected', 'connecting', 'disconnected', 'simulated', 'replay', or 'stale'"
    )
    data_source: str = Field(..., description="'simulated', 'hardware', or 'replay'")
    detection_engine_status: str = Field(..., description="'active', 'idle', or 'stopped'")
    uptime_seconds: float = Field(..., description="Seconds since backend service started")
    started_at: str = Field(..., description="ISO 8601 startup timestamp")
    data_stale: bool = Field(False, description="True if no incoming packets arrived for > stale timeout")
    last_packet_received_at: Optional[str] = Field(None, description="ISO timestamp of last packet arrival")
    seconds_since_last_packet: Optional[float] = Field(None, description="Seconds elapsed since last packet arrival")
    source_mode: Optional[str] = Field(None, description="'simulated', 'hardware', or 'replay'")
    serial_port: Optional[str] = None
    baudrate: Optional[int] = None
    replay_file: Optional[str] = None
    replay_speed: Optional[float] = None
    replay_state: Optional[str] = None
    replay_index: Optional[int] = None
    replay_total: Optional[int] = None
    last_error: Optional[str] = None


class DetectionCurrent(BaseModel):
    occupancy: OccupancyState
    motion: MotionState
    motion_state: MotionLabel = MotionLabel.UNKNOWN
    presence_state: PresenceState = PresenceState.UNKNOWN
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Confidence score if available (0.0 to 1.0)")
    timestamp: str = Field(..., description="ISO 8601 timestamp of last evaluation")
    is_simulated: bool = Field(True, description="Explicit flag indicating whether the measurement is simulated/replayed")
    data_source: str = Field("simulated", description="'simulated', 'hardware', or 'replay'")
    details: Optional[Dict[str, Any]] = Field(default=None, description="Detailed metrics explaining detection state")


class DetectionRecord(BaseModel):
    id: Optional[int] = None
    timestamp: str
    occupancy: OccupancyState
    motion: MotionState
    confidence: Optional[float] = None
    is_simulated: bool = True


class DetectionHistoryResponse(BaseModel):
    records: List[DetectionRecord]
    total: int


class CsiFeatures(BaseModel):
    mean_amplitude: float
    variance: float
    dynamic_ratio: float
    subcarrier_count: int


class SignalInfo(BaseModel):
    rssi: Optional[int] = Field(None, description="RSSI in dBm if available")
    packet_rate_hz: float = Field(..., description="Estimated packet rate in packets/sec")
    csi_features: Optional[CsiFeatures] = Field(None, description="Extracted CSI signal features")
    hms_telemetry: Optional[HmsTelemetry] = Field(None, description="Latest ESP32-S3 HMS structured telemetry")
    timestamp: str = Field(..., description="ISO 8601 timestamp of latest signal sample")
    data_source: str = Field(..., description="'simulated', 'hardware', or 'replay'")
    is_simulated: bool = Field(True, description="Explicit flag indicating whether the signal is simulated/replayed")


class EventType(str, Enum):
    MOTION_STARTED = "motion_started"
    MOTION_STOPPED = "motion_stopped"
    OCCUPANCY_CHANGED = "occupancy_changed"
    DEVICE_CONNECTED = "device_connected"
    DEVICE_DISCONNECTED = "device_disconnected"
    DATA_STREAM_STALE = "data_stream_stale"
    DATA_STREAM_RECOVERED = "data_stream_recovered"
    REPLAY_STARTED = "replay_started"
    REPLAY_STOPPED = "replay_stopped"


class EventRecord(BaseModel):
    id: Optional[int] = None
    event_type: EventType
    description: str
    timestamp: str
    metadata: Optional[Dict[str, Any]] = None


class EventsResponse(BaseModel):
    events: List[EventRecord]
    total: int


class ModelMetrics(BaseModel):
    model_name: str
    status: str
    evaluation_data_available: bool
    metrics: Optional[Dict[str, Any]] = None
    note: str


class DeviceInfo(BaseModel):
    device_id: str
    name: str
    connection_status: str
    firmware_version: Optional[str] = None
    data_source: str
    mac_address: Optional[str] = None
    channel: Optional[int] = None
    peer: Optional[str] = None
    port: Optional[str] = None
    baudrate: Optional[int] = None
    target: Optional[str] = None


class SystemControlResponse(BaseModel):
    status: str
    message: str
    data_source: str
    engine_running: bool
    device_connection_status: Optional[str] = None
    last_error: Optional[str] = None


class SimulationMode(str, Enum):
    EMPTY = "empty"
    STATIONARY = "stationary"
    MOVEMENT = "movement"
    CYCLE = "cycle"


class SimulationScenarioResponse(BaseModel):
    status: str
    message: str
    mode: Optional[SimulationMode] = None


class SourceSwitchRequest(BaseModel):
    source: SourceMode
    serial_port: Optional[str] = None
    baudrate: Optional[int] = Field(default=None, ge=1200, le=5000000)
    replay_file: Optional[str] = None
    replay_speed: float = Field(default=1.0, ge=0.05, le=50.0)
    replay_loop: bool = False
    auto_start: bool = True


class SourceSwitchResponse(BaseModel):
    status: str
    message: str
    data_source: str
    device_connection_status: str
    engine_running: bool
    last_error: Optional[str] = None


class SerialPortInfo(BaseModel):
    device: str
    description: Optional[str] = None
    hwid: Optional[str] = None
    manufacturer: Optional[str] = None
    vid: Optional[str] = None
    pid: Optional[str] = None


class SerialPortsResponse(BaseModel):
    ports: List[SerialPortInfo]
    total: int


class ReplayFileInfo(BaseModel):
    name: str
    path: str
    size_bytes: int


class ReplayFilesResponse(BaseModel):
    files: List[ReplayFileInfo]
    total: int


class WebSocketMessage(BaseModel):
    type: str  # "status" | "detection" | "signal" | "event"
    timestamp: str
    data: Dict[str, Any]
