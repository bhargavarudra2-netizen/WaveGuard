import asyncio
import time
from datetime import datetime
from typing import Optional, Callable, Any

from ..core.config import settings
from ..core.state import ApplicationState
from ..models.schemas import (
    SignalInfo,
    DetectionCurrent,
    HmsTelemetry,
    OccupancyState,
    MotionState,
    MotionLabel,
    PresenceState,
)
from ..simulation.base import BaseCsiSource, CsiPacket
from ..simulation.source import CsiSimulatorSource
from ..sources.hms_parser import HmsSample
from ..sources.hms_serial_source import HmsSerialSource
from ..sources.hms_replay_source import HmsReplaySource
from .signal_processor import CsiSignalProcessor
from .detection_engine import DetectionEngine
from .storage import StorageService
from .event_service import EventService


class DataManager:
    """
    Central manager coordinating:
    - Active data source (synthetic CSI simulator, live ESP32-S3 HMS serial, or saved HMS replay)
    - Signal processing / HMS telemetry mapping
    - Detection engine evaluation (strict motion vs presence separation)
    - Event tracking and SQLite persistence
    - State synchronization and WebSocket broadcasting
    - Stale-data watchdog monitoring
    """

    def __init__(
        self,
        app_state: ApplicationState,
        storage: StorageService,
        event_service: EventService,
        source: Optional[BaseCsiSource] = None,
        stale_timeout_seconds: Optional[float] = None,
    ):
        self.state = app_state
        self.storage = storage
        self.event_service = event_service
        self.source: BaseCsiSource = source or CsiSimulatorSource()
        self.signal_processor = CsiSignalProcessor()
        self.detection_engine = DetectionEngine()
        self.stale_timeout_seconds = (
            stale_timeout_seconds
            if stale_timeout_seconds is not None
            else settings.CSI_STALE_TIMEOUT_SECONDS
        )

        self._task: Optional[asyncio.Task] = None
        self._lock = asyncio.Lock()
        self._broadcast_callback: Optional[Callable[[str, Any], Any]] = None
        self._last_save_time = 0.0
        self._last_broadcast_time = 0.0
        self._prev_saved_motion: Optional[MotionState] = None

        # Sync initial metadata from provided source
        self._sync_initial_source_metadata()

    def _is_hms_source(self) -> bool:
        return isinstance(self.source, (HmsSerialSource, HmsReplaySource)) or (
            self.state.data_source_type in ("hardware", "replay")
        )

    def _sync_initial_source_metadata(self) -> None:
        info = self.source.get_source_info()
        src_type = info.get("type", "simulated")
        is_sim = bool(info.get("is_simulated", src_type != "hardware"))
        self.state.data_source_type = src_type
        self.state.device_name = info.get("device_id", "ESP32S3")
        self.state.source_info = info
        self.state.last_error = info.get("last_error")
        self.state.connection_state = info.get(
            "connection_state",
            "simulated" if src_type == "simulated" else "disconnected",
        )
        self.detection_engine.data_source = src_type
        self.detection_engine.is_simulated = is_sim

    def set_broadcast_callback(self, callback: Callable[[str, Any], Any]) -> None:
        self._broadcast_callback = callback

    async def _broadcast_current_state(self, now_mono: Optional[float] = None) -> None:
        if not self._broadcast_callback:
            return
        try:
            await self._broadcast_callback("live_update", {
                "detection": self.state.current_detection.model_dump(),
                "signal": self.state.latest_signal.model_dump(),
                "system": self.state.get_system_status(now_mono).model_dump(),
            })
        except Exception:
            pass

    def switch_source(self, new_source: BaseCsiSource) -> None:
        was_running = self.state.is_running
        if was_running:
            asyncio.create_task(self.stop())

        self.source = new_source
        self._sync_initial_source_metadata()

        if was_running:
            asyncio.create_task(self.start())

    async def switch_source_async(
        self,
        new_source: BaseCsiSource,
        auto_start: bool = True,
    ) -> bool:
        """Atomically stop active source, swap to new_source, reset buffers, and optionally start."""
        if self.state.is_running:
            await self.stop()

        async with self._lock:
            self.source = new_source
            self.detection_engine.reset()
            self.signal_processor.reset()
            self.event_service.reset_transition_tracking()
            self.state.reset_packet_rate()
            self.state.data_stale = False
            self.state.device_connected = False
            self.state.last_packet_arrival_monotonic = None
            self.state.last_packet_received_at = None
            self._prev_saved_motion = None
            self._sync_initial_source_metadata()

            info = self.source.get_source_info()
            src_type = info.get("type", "simulated")
            is_sim = bool(info.get("is_simulated", src_type != "hardware"))
            is_hms = isinstance(new_source, (HmsSerialSource, HmsReplaySource))

            self.state.current_detection = DetectionCurrent(
                occupancy=OccupancyState.UNCERTAIN,
                motion=MotionState.UNKNOWN if is_hms else MotionState.INACTIVE,
                motion_state=MotionLabel.UNKNOWN if is_hms else MotionLabel.INACTIVE,
                presence_state=PresenceState.UNKNOWN,
                confidence=None if is_hms else 0.5,
                timestamp=datetime.now().isoformat(),
                is_simulated=is_sim,
                data_source=src_type,
                details={"reason": "source_initialized"},
            )
            self.state.latest_signal = SignalInfo(
                rssi=None if is_hms else -45,
                packet_rate_hz=0.0,
                csi_features=None if is_hms else self.state.latest_signal.csi_features,
                hms_telemetry=None,
                timestamp=datetime.now().isoformat(),
                data_source=src_type,
                is_simulated=is_sim,
            )

        if auto_start:
            return await self.start()

        await self._broadcast_current_state()
        return True

    async def start(self) -> bool:
        async with self._lock:
            if self.state.is_running:
                return True

            if isinstance(self.source, HmsSerialSource):
                self.state.connection_state = "connecting"

            connected = await self.source.connect()
            info = self.source.get_source_info()

            self.state.source_info = info
            self.state.data_source_type = info.get("type", "simulated")
            self.state.device_name = info.get("device_id", "ESP32S3")
            self.state.device_connected = connected
            self.state.last_error = info.get("last_error")
            self.state.connection_state = info.get(
                "connection_state",
                "simulated" if self.state.data_source_type == "simulated" else ("connected" if connected else "disconnected"),
            )
            self.state.is_running = True
            self.state.data_stale = False
            self.state.reset_packet_rate()
            self.state.last_packet_arrival_monotonic = time.monotonic() if connected else None

            if isinstance(self.source, HmsReplaySource):
                self.event_service.record_replay_started(
                    replay_file=info.get("replay_file", self.source.raw_file_path),
                    speed=self.source.speed,
                    total_samples=self.source.total_samples,
                )
            elif connected:
                self.event_service.record_device_connected(
                    device_name=self.state.device_name,
                    data_source=self.state.data_source_type,
                )
            else:
                self.event_service.record_device_disconnected(
                    device_name=self.state.device_name,
                    reason=self.state.last_error or "Hardware port unavailable",
                )

            self._task = asyncio.create_task(self._processing_loop())
            await self._broadcast_current_state()
            return connected

    async def stop(self) -> bool:
        async with self._lock:
            if not self.state.is_running:
                await self.source.disconnect()
                self.state.device_connected = False
                self.state.connection_state = "disconnected"
                self.state.source_info = self.source.get_source_info()
                return True

            self.state.is_running = False
            self.state.data_stale = False
            self.state.last_packet_arrival_monotonic = None
            self.state.reset_packet_rate()
            self.state.latest_signal.packet_rate_hz = 0.0

            if self._task:
                self._task.cancel()
                try:
                    await self._task
                except asyncio.CancelledError:
                    pass
                self._task = None

            await self.source.disconnect()
            self.state.device_connected = False
            self.state.connection_state = "disconnected"
            info = self.source.get_source_info()
            self.state.source_info = info

            if isinstance(self.source, HmsReplaySource):
                self.event_service.record_replay_stopped(
                    replay_file=info.get("replay_file", self.source.raw_file_path),
                    reason="Stopped by user",
                )
            else:
                self.event_service.record_device_disconnected(
                    device_name=self.state.device_name,
                    reason="Service stopped by user",
                )

            await self._broadcast_current_state()
            return True

    async def handle_watchdog_tick(self, now_mono: Optional[float] = None) -> bool:
        """
        Check if the incoming telemetry stream has become stale.
        Transitions state to stale and emits an alert if elapsed time >= timeout.
        Returns True if state transitioned to stale in this tick.
        """
        if not self.state.is_running or self.state.last_packet_arrival_monotonic is None:
            return False

        current_mono = now_mono if now_mono is not None else time.monotonic()
        elapsed = current_mono - self.state.last_packet_arrival_monotonic

        if elapsed >= self.stale_timeout_seconds:
            if not self.state.data_stale:
                self.state.data_stale = True
                is_hms = self._is_hms_source()
                src_info = self.source.get_source_info()
                is_sim = bool(src_info.get("is_simulated", self.state.data_source_type != "hardware"))

                stale_detection = self.detection_engine.mark_stale(
                    details={
                        "reason": "stale_data_timeout",
                        "seconds_since_last_packet": round(elapsed, 2),
                    },
                    is_hms=is_hms,
                    data_source=self.state.data_source_type,
                    is_simulated=is_sim,
                )
                self.state.current_detection = stale_detection
                self.state.reset_packet_rate()
                self.state.latest_signal.packet_rate_hz = 0.0

                self.event_service.record_data_stream_stale(elapsed)
                await self._broadcast_current_state(current_mono)
                return True

        return False

    async def _processing_loop(self) -> None:
        try:
            while self.state.is_running:
                try:
                    # Check unexpected hardware disconnect before reading next packet
                    if isinstance(self.source, HmsSerialSource):
                        disconnect_err = self.source.pop_disconnect_notification()
                        if disconnect_err:
                            self.state.device_connected = False
                            self.state.connection_state = "disconnected"
                            self.state.last_error = disconnect_err
                            self.state.source_info = self.source.get_source_info()
                            self.event_service.record_device_disconnected(
                                device_name=self.state.device_name,
                                reason=disconnect_err,
                            )
                            await self._broadcast_current_state(time.monotonic())

                    packet = await self.source.get_next_packet()
                    now_mono = time.monotonic()
                    info = self.source.get_source_info()
                    self.state.source_info = info
                    self.state.device_connected = self.source.is_connected()
                    self.state.last_error = info.get("last_error")
                    if self.state.data_source_type != "simulated":
                        self.state.connection_state = info.get(
                            "connection_state",
                            "connected" if self.state.device_connected else "disconnected",
                        )

                    if packet:
                        was_stale = self.state.data_stale
                        if self.state.last_packet_arrival_monotonic is None:
                            self.state.last_packet_arrival_monotonic = now_mono
                        self.state.last_packet_arrival_monotonic = now_mono
                        self.state.last_packet_received_at = packet.metadata.get(
                            "host_received_at",
                            datetime.now().isoformat(),
                        )
                        self.state.packet_counter += 1

                        if was_stale:
                            self.state.data_stale = False
                            self.detection_engine.reset()
                            self.signal_processor.reset()
                            self.state.reset_packet_rate()
                            self.event_service.record_data_stream_recovered()

                        rate = self.state.update_packet_rate()

                        if "hms_sample" in packet.metadata:
                            sample = HmsSample(**packet.metadata["hms_sample"])
                            hms_tel = HmsTelemetry(
                                host_received_at=self.state.last_packet_received_at,
                                **sample.to_dict(),
                            )
                            sig_info = SignalInfo(
                                rssi=None,
                                packet_rate_hz=rate,
                                csi_features=None,
                                hms_telemetry=hms_tel,
                                timestamp=packet.timestamp,
                                data_source=self.state.data_source_type,
                                is_simulated=packet.is_simulated,
                            )
                            detection = self.detection_engine.evaluate_hms(
                                sample=sample,
                                data_source=self.state.data_source_type,
                                is_simulated=packet.is_simulated,
                                timestamp=packet.timestamp,
                            )
                        else:
                            features = self.signal_processor.process_packet(packet)
                            sig_info = SignalInfo(
                                rssi=packet.rssi,
                                packet_rate_hz=rate,
                                csi_features=features,
                                hms_telemetry=None,
                                timestamp=packet.timestamp,
                                data_source=self.state.data_source_type,
                                is_simulated=packet.is_simulated,
                            )
                            detection = self.detection_engine.evaluate(packet, features)

                        self.state.latest_signal = sig_info
                        self.state.current_detection = detection
                        self.state.last_valid_detection = detection

                        events_created = self.event_service.check_state_transitions(
                            new_occupancy=detection.occupancy,
                            new_motion=detection.motion,
                            timestamp=detection.timestamp,
                        )

                        # Persist detection history periodically or immediately on motion transition
                        now_wall = time.time()
                        motion_changed = (
                            self._prev_saved_motion is not None
                            and detection.motion != self._prev_saved_motion
                        )
                        if motion_changed or (now_wall - self._last_save_time >= 1.0):
                            self.storage.add_detection_record(
                                timestamp=detection.timestamp,
                                occupancy=detection.occupancy,
                                motion=detection.motion,
                                confidence=detection.confidence,
                                is_simulated=detection.is_simulated,
                            )
                            self._last_save_time = now_wall
                            self._prev_saved_motion = detection.motion

                        # Broadcast immediately on transition/recovery or at up to ~10 Hz
                        if was_stale or events_created or (now_mono - self._last_broadcast_time >= 0.095):
                            self._last_broadcast_time = now_mono
                            await self._broadcast_current_state(now_mono)

                    else:
                        # Clean EOF completion for replay source
                        if isinstance(self.source, HmsReplaySource) and self.source.is_completed:
                            self.state.is_running = False
                            await self.source.disconnect()
                            self.state.device_connected = False
                            self.state.connection_state = "disconnected"
                            self.state.reset_packet_rate()
                            self.state.latest_signal.packet_rate_hz = 0.0
                            final_info = self.source.get_source_info()
                            self.state.source_info = final_info
                            self.event_service.record_replay_stopped(
                                replay_file=final_info.get("replay_file", self.source.raw_file_path),
                                reason=f"Completed {self.source.total_samples} samples",
                            )
                            await self._broadcast_current_state(now_mono)
                            break

                        await self.handle_watchdog_tick(now_mono)

                except Exception:
                    await self.handle_watchdog_tick(time.monotonic())

                # Self-paced sources (HMS serial / replay) handle timing in get_next_packet();
                # simulator/test sources rely on STREAM_INTERVAL_SECONDS pacing.
                if isinstance(self.source, (HmsSerialSource, HmsReplaySource)):
                    await asyncio.sleep(0.001 if packet else 0.05)
                else:
                    await asyncio.sleep(settings.STREAM_INTERVAL_SECONDS)
        except asyncio.CancelledError:
            pass
