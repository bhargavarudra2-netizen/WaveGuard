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


class SystemStatus(BaseModel):
    backend_status: str = Field(..., description="'running' or 'stopped'")
    device_connection_status: str = Field(..., description="'connected', 'disconnected', 'simulated', or 'stale'")
    data_source: str = Field(..., description="'simulated' or 'hardware'")
    detection_engine_status: str = Field(..., description="'active', 'idle', or 'stopped'")
    uptime_seconds: float = Field(..., description="Seconds since backend service started")
    started_at: str = Field(..., description="ISO 8601 startup timestamp")
    data_stale: bool = Field(False, description="True if no incoming CSI packets arrived for > 3.0s")
    last_packet_received_at: Optional[str] = Field(None, description="ISO timestamp of last packet arrival")
    seconds_since_last_packet: Optional[float] = Field(None, description="Seconds elapsed since last packet arrival")


class DetectionCurrent(BaseModel):
    occupancy: OccupancyState
    motion: MotionState
    confidence: Optional[float] = Field(None, ge=0.0, le=1.0, description="Confidence score if available (0.0 to 1.0)")
    timestamp: str = Field(..., description="ISO 8601 timestamp of last evaluation")
    is_simulated: bool = Field(True, description="Explicit flag indicating whether the measurement is simulated")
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
    timestamp: str = Field(..., description="ISO 8601 timestamp of latest signal sample")
    data_source: str = Field(..., description="'simulated' or 'hardware'")
    is_simulated: bool = Field(True, description="Explicit flag indicating whether the signal is simulated")


class EventType(str, Enum):
    MOTION_STARTED = "motion_started"
    MOTION_STOPPED = "motion_stopped"
    OCCUPANCY_CHANGED = "occupancy_changed"
    DEVICE_CONNECTED = "device_connected"
    DEVICE_DISCONNECTED = "device_disconnected"
    DATA_STREAM_STALE = "data_stream_stale"
    DATA_STREAM_RECOVERED = "data_stream_recovered"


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


class SystemControlResponse(BaseModel):
    status: str
    message: str
    data_source: str
    engine_running: bool


class SimulationMode(str, Enum):
    EMPTY = "empty"
    STATIONARY = "stationary"
    MOVEMENT = "movement"
    CYCLE = "cycle"


class SimulationScenarioResponse(BaseModel):
    status: str
    message: str
    mode: Optional[SimulationMode] = None


class WebSocketMessage(BaseModel):
    type: str  # "status" | "detection" | "signal" | "event"
    timestamp: str
    data: Dict[str, Any]
