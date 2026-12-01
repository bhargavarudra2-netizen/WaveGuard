import time
from datetime import datetime
from typing import Optional, Dict, Any
from ..models.schemas import (
    SystemStatus,
    DetectionCurrent,
    SignalInfo,
    OccupancyState,
    MotionState,
    MotionLabel,
    PresenceState,
    CsiFeatures,
)


class ApplicationState:
    """Thread-safe / async state holder for live metrics and system health."""

    def __init__(self):
        self.started_at: float = time.time()
        self.started_at_iso: str = datetime.now().isoformat()
        self.backend_status: str = "running"
        self.is_running: bool = False
        self.data_source_type: str = "simulated"  # "simulated" | "hardware" | "replay"
        self.device_connected: bool = False
        self.connection_state: str = "disconnected"  # "disconnected" | "connecting" | "connected" | "simulated" | "replay"
        self.device_name: str = "VIRTUAL-ESP32S3-01"
        self.source_info: Dict[str, Any] = {}
        self.last_error: Optional[str] = None

        # Current detection snapshot
        self.current_detection: DetectionCurrent = DetectionCurrent(
            occupancy=OccupancyState.UNCERTAIN,
            motion=MotionState.INACTIVE,
            motion_state=MotionLabel.INACTIVE,
            presence_state=PresenceState.UNKNOWN,
            confidence=0.5,
            timestamp=datetime.now().isoformat(),
            is_simulated=True,
            data_source="simulated",
            details={"status": "initializing"},
        )

        # Latest signal snapshot
        self.latest_signal: SignalInfo = SignalInfo(
            rssi=-45,
            packet_rate_hz=0.0,
            csi_features=CsiFeatures(
                mean_amplitude=50.0,
                variance=0.0,
                dynamic_ratio=0.0,
                subcarrier_count=64,
            ),
            hms_telemetry=None,
            timestamp=datetime.now().isoformat(),
            data_source="simulated",
            is_simulated=True,
        )

        # Watchdog & staleness tracking
        self.last_packet_arrival_monotonic: Optional[float] = None
        self.last_packet_received_at: Optional[str] = None
        self.data_stale: bool = False
        self.last_valid_detection: Optional[DetectionCurrent] = None

        # Performance counters
        self.packet_counter: int = 0
        self.last_rate_calc_time: float = time.time()
        self.last_packet_count: int = 0
        self.current_packet_rate: float = 0.0

    @property
    def uptime_seconds(self) -> float:
        return round(time.time() - self.started_at, 2)

    def seconds_since_last_packet(self, now_mono: Optional[float] = None) -> Optional[float]:
        if self.last_packet_arrival_monotonic is None:
            return None
        current_mono = now_mono if now_mono is not None else time.monotonic()
        return round(max(0.0, current_mono - self.last_packet_arrival_monotonic), 2)

    def reset_packet_rate(self) -> None:
        self.current_packet_rate = 0.0
        self.last_rate_calc_time = time.time()
        self.last_packet_count = self.packet_counter

    def update_packet_rate(self) -> float:
        now = time.time()
        dt = now - self.last_rate_calc_time
        if dt >= 1.0:
            count_diff = self.packet_counter - self.last_packet_count
            self.current_packet_rate = round(max(0, count_diff) / dt, 1)
            self.last_rate_calc_time = now
            self.last_packet_count = self.packet_counter
        elif self.current_packet_rate == 0.0 and dt >= 0.2:
            # Responsive early estimate during first second after start/recovery
            count_diff = self.packet_counter - self.last_packet_count
            if count_diff > 0:
                self.current_packet_rate = round(count_diff / dt, 1)
        return self.current_packet_rate

    def get_system_status(self, now_mono: Optional[float] = None) -> SystemStatus:
        engine_status = "active" if self.is_running else "stopped"
        if self.data_stale:
            dev_status = "stale"
        elif self.data_source_type == "simulated":
            dev_status = "simulated"
        elif self.data_source_type == "replay":
            dev_status = "replay" if (self.is_running and self.device_connected) else "disconnected"
        else:
            # hardware
            if self.connection_state == "connecting":
                dev_status = "connecting"
            elif self.device_connected:
                dev_status = "connected"
            else:
                dev_status = "disconnected"

        src_info = self.source_info or {}
        return SystemStatus(
            backend_status=self.backend_status,
            device_connection_status=dev_status,
            data_source=self.data_source_type,
            detection_engine_status=engine_status,
            uptime_seconds=self.uptime_seconds,
            started_at=self.started_at_iso,
            data_stale=self.data_stale,
            last_packet_received_at=self.last_packet_received_at,
            seconds_since_last_packet=self.seconds_since_last_packet(now_mono),
            source_mode=self.data_source_type,
            serial_port=src_info.get("port"),
            baudrate=src_info.get("baudrate"),
            replay_file=src_info.get("replay_file"),
            replay_speed=src_info.get("replay_speed"),
            replay_state=src_info.get("replay_state"),
            replay_index=src_info.get("replay_index"),
            replay_total=src_info.get("replay_total"),
            last_error=src_info.get("last_error") or self.last_error,
        )
