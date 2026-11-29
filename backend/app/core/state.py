import time
from datetime import datetime
from typing import Optional, Dict, Any, List
from ..models.schemas import (
    SystemStatus,
    DetectionCurrent,
    SignalInfo,
    OccupancyState,
    MotionState,
    CsiFeatures
)


class ApplicationState:
    """Thread-safe / async state holder for live metrics and system health."""

    def __init__(self):
        self.started_at: float = time.time()
        self.started_at_iso: str = datetime.now().isoformat()
        self.backend_status: str = "running"
        self.is_running: bool = False
        self.data_source_type: str = "simulated"
        self.device_connected: bool = False
        self.device_name: str = "VIRTUAL-ESP32S3-01"

        # Current detection snapshot
        self.current_detection: DetectionCurrent = DetectionCurrent(
            occupancy=OccupancyState.UNCERTAIN,
            motion=MotionState.INACTIVE,
            confidence=0.5,
            timestamp=datetime.now().isoformat(),
            is_simulated=True,
            details={"status": "initializing"}
        )

        # Latest signal snapshot
        self.latest_signal: SignalInfo = SignalInfo(
            rssi=-45,
            packet_rate_hz=0.0,
            csi_features=CsiFeatures(
                mean_amplitude=50.0,
                variance=0.0,
                dynamic_ratio=0.0,
                subcarrier_count=64
            ),
            timestamp=datetime.now().isoformat(),
            data_source="simulated",
            is_simulated=True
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

    def update_packet_rate(self) -> float:
        now = time.time()
        dt = now - self.last_rate_calc_time
        if dt >= 1.0:
            count_diff = self.packet_counter - self.last_packet_count
            self.current_packet_rate = round(count_diff / dt, 1)
            self.last_rate_calc_time = now
            self.last_packet_count = self.packet_counter
        return self.current_packet_rate

    def get_system_status(self, now_mono: Optional[float] = None) -> SystemStatus:
        engine_status = "active" if self.is_running else "stopped"
        if self.data_stale:
            dev_status = "stale"
        elif self.data_source_type == "simulated":
            dev_status = "simulated"
        else:
            dev_status = "connected" if self.device_connected else "disconnected"

        return SystemStatus(
            backend_status=self.backend_status,
            device_connection_status=dev_status,
            data_source=self.data_source_type,
            detection_engine_status=engine_status,
            uptime_seconds=self.uptime_seconds,
            started_at=self.started_at_iso,
            data_stale=self.data_stale,
            last_packet_received_at=self.last_packet_received_at,
            seconds_since_last_packet=self.seconds_since_last_packet(now_mono)
        )
