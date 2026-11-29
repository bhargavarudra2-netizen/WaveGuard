import asyncio
import time
from datetime import datetime
from typing import Optional, Callable, Any, List

from ..core.config import settings
from ..core.state import ApplicationState
from ..models.schemas import (
    SignalInfo,
    DetectionCurrent,
    EventRecord,
    OccupancyState,
    MotionState
)
from ..simulation.base import BaseCsiSource, CsiPacket
from ..simulation.source import CsiSimulatorSource, HardwareSerialSource
from .signal_processor import CsiSignalProcessor
from .detection_engine import DetectionEngine
from .storage import StorageService
from .event_service import EventService


class DataManager:
    """
    Central manager coordinating:
    - CSI data source (simulated or hardware)
    - Signal processing and feature extraction
    - Detection engine evaluation
    - Event tracking and SQLite persistence
    - State synchronization
    - WebSocket streaming callbacks
    - Stale-data watchdog monitoring
    """

    def __init__(
        self,
        app_state: ApplicationState,
        storage: StorageService,
        event_service: EventService,
        source: Optional[BaseCsiSource] = None,
        stale_timeout_seconds: Optional[float] = None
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

    def set_broadcast_callback(self, callback: Callable[[str, Any], Any]) -> None:
        self._broadcast_callback = callback

    def switch_source(self, new_source: BaseCsiSource) -> None:
        was_running = self.state.is_running
        if was_running:
            asyncio.create_task(self.stop())

        self.source = new_source
        info = new_source.get_source_info()
        self.state.data_source_type = info.get("type", "simulated")
        self.state.device_name = info.get("device_id", "Unknown")

        if was_running:
            asyncio.create_task(self.start())

    async def start(self) -> bool:
        async with self._lock:
            if self.state.is_running:
                return True

            connected = await self.source.connect()
            self.state.device_connected = connected
            self.state.is_running = True
            self.state.data_stale = False
            self.state.last_packet_arrival_monotonic = time.monotonic()

            info = self.source.get_source_info()
            self.state.data_source_type = info.get("type", "simulated")
            self.state.device_name = info.get("device_id", "ESP32S3")

            self.event_service.record_device_connected(
                device_name=self.state.device_name,
                data_source=self.state.data_source_type
            )

            self._task = asyncio.create_task(self._processing_loop())
            return True

    async def stop(self) -> bool:
        async with self._lock:
            if not self.state.is_running:
                return True

            self.state.is_running = False
            self.state.data_stale = False
            self.state.last_packet_arrival_monotonic = None

            if self._task:
                self._task.cancel()
                try:
                    await self._task
                except asyncio.CancelledError:
                    pass
                self._task = None

            await self.source.disconnect()
            self.state.device_connected = False

            self.event_service.record_device_disconnected(
                device_name=self.state.device_name,
                reason="Service stopped by user"
            )
            return True

    async def handle_watchdog_tick(self, now_mono: Optional[float] = None) -> bool:
        """
        Check if the incoming CSI stream has become stale.
        Transitions state to stale and emits an alert if elapsed time >= timeout.
        Returns True if state transitioned to stale in this tick.
        """
        if not self.state.is_running or self.state.last_packet_arrival_monotonic is None:
            return False

        current_mono = now_mono if now_mono is not None else time.monotonic()
        elapsed = current_mono - self.state.last_packet_arrival_monotonic

        if elapsed >= self.stale_timeout_seconds:
            if not self.state.data_stale:
                # Transition to STALE state (fires exactly once per outage)
                self.state.data_stale = True
                stale_detection = self.detection_engine.mark_stale(
                    details={
                        "reason": "stale_data_timeout",
                        "seconds_since_last_packet": round(elapsed, 2)
                    }
                )
                self.state.current_detection = stale_detection
                self.state.latest_signal.packet_rate_hz = 0.0

                # Log event once
                self.event_service.record_data_stream_stale(elapsed)

                # Broadcast immediately to all connected clients
                if self._broadcast_callback:
                    try:
                        await self._broadcast_callback("live_update", {
                            "detection": stale_detection.model_dump(),
                            "signal": self.state.latest_signal.model_dump(),
                            "system": self.state.get_system_status(current_mono).model_dump()
                        })
                    except Exception:
                        pass

                return True

        return False

    async def _processing_loop(self) -> None:
        try:
            while self.state.is_running:
                try:
                    packet = await self.source.get_next_packet()
                    now_mono = time.monotonic()

                    if packet:
                        was_stale = self.state.data_stale
                        self.state.last_packet_arrival_monotonic = now_mono
                        self.state.last_packet_received_at = datetime.now().isoformat()
                        self.state.packet_counter += 1

                        # If recovering from a stale outage, notify and reset engine buffer
                        if was_stale:
                            self.state.data_stale = False
                            self.detection_engine.reset()
                            self.signal_processor.reset()
                            self.event_service.record_data_stream_recovered()

                        features = self.signal_processor.process_packet(packet)
                        rate = self.state.update_packet_rate()

                        # Update Signal Info
                        sig_info = SignalInfo(
                            rssi=packet.rssi,
                            packet_rate_hz=rate,
                            csi_features=features,
                            timestamp=packet.timestamp,
                            data_source=self.state.data_source_type,
                            is_simulated=packet.is_simulated
                        )
                        self.state.latest_signal = sig_info

                        # Evaluate Detection State
                        detection = self.detection_engine.evaluate(packet, features)
                        self.state.current_detection = detection
                        self.state.last_valid_detection = detection

                        # Check for state transitions and record events
                        self.event_service.check_state_transitions(
                            new_occupancy=detection.occupancy,
                            new_motion=detection.motion,
                            timestamp=detection.timestamp
                        )

                        # Persist detection history periodically (every 1 second or on state change)
                        now = time.time()
                        if now - self._last_save_time >= 1.0:
                            self.storage.add_detection_record(
                                timestamp=detection.timestamp,
                                occupancy=detection.occupancy,
                                motion=detection.motion,
                                confidence=detection.confidence,
                                is_simulated=detection.is_simulated
                            )
                            self._last_save_time = now

                        # Broadcast over WebSocket if callback is set
                        if self._broadcast_callback:
                            try:
                                await self._broadcast_callback("live_update", {
                                    "detection": detection.model_dump(),
                                    "signal": sig_info.model_dump(),
                                    "system": self.state.get_system_status(now_mono).model_dump()
                                })
                            except Exception:
                                pass

                    else:
                        # No packet arrived in this tick — check watchdog timeout
                        await self.handle_watchdog_tick(now_mono)

                except Exception:
                    # Prevent transient loop errors from terminating the watchdog task
                    await self.handle_watchdog_tick(time.monotonic())

                await asyncio.sleep(settings.STREAM_INTERVAL_SECONDS)
        except asyncio.CancelledError:
            pass
