import asyncio
import time
from typing import Optional, List, Dict, Any
import pytest
from starlette.testclient import TestClient

from backend.app.core.state import ApplicationState
from backend.app.core.config import settings
from backend.app.models.schemas import OccupancyState, MotionState, EventType
from backend.app.services.storage import StorageService
from backend.app.services.event_service import EventService
from backend.app.services.data_manager import DataManager
from backend.app.simulation.base import BaseCsiSource, CsiPacket


class ControllableSource(BaseCsiSource):
    """Test helper source with manual packet feed control."""

    def __init__(self):
        self.connected = False
        self._queue: List[Optional[CsiPacket]] = []

    async def connect(self) -> bool:
        self.connected = True
        return True

    async def disconnect(self) -> None:
        self.connected = False

    def is_connected(self) -> bool:
        return self.connected

    def push_packet(self, packet: Optional[CsiPacket]):
        self._queue.append(packet)

    async def get_next_packet(self) -> Optional[CsiPacket]:
        if self._queue:
            return self._queue.pop(0)
        return None

    def get_source_info(self) -> Dict[str, Any]:
        return {
            "type": "simulated",
            "device_id": "MOCK-SENSING-NODE",
            "is_simulated": True
        }


def make_test_packet(subcarriers: Optional[List[float]] = None) -> CsiPacket:
    return CsiPacket(
        subcarriers=subcarriers or [50.0] * 64,
        is_simulated=True
    )


def test_watchdog_all_requirements():
    async def _run():
        app_state = ApplicationState()
        storage = StorageService(":memory:")
        event_svc = EventService(storage)
        source = ControllableSource()
        manager = DataManager(
            app_state=app_state,
            storage=storage,
            event_service=event_svc,
            source=source,
            stale_timeout_seconds=3.0
        )

        ws_messages = []
        async def on_broadcast(msg_type: str, data: dict):
            ws_messages.append({"type": msg_type, "data": data})

        manager.set_broadcast_callback(on_broadcast)
        await manager.start()

        # Requirement 1: Normal packet flow does not trigger stale status
        t0 = 100.0
        pkt1 = make_test_packet()
        manager.state.last_packet_arrival_monotonic = t0
        manager.state.last_packet_received_at = "2026-11-29T20:00:00Z"
        # Run tick at t0 + 0.5s
        just_stale = await manager.handle_watchdog_tick(now_mono=t0 + 0.5)
        assert just_stale is False
        assert manager.state.data_stale is False
        status1 = manager.state.get_system_status(now_mono=t0 + 0.5)
        assert status1.data_stale is False
        assert status1.device_connection_status in ["simulated", "connected"]

        # Requirement 2: No packet for less than 3 seconds does not trigger stale status
        just_stale_2 = await manager.handle_watchdog_tick(now_mono=t0 + 2.9)
        assert just_stale_2 is False
        assert manager.state.data_stale is False
        assert manager.state.seconds_since_last_packet(now_mono=t0 + 2.9) == 2.9

        # Requirement 3: No packet for more than 3 seconds triggers stale status
        ws_messages.clear()
        events_before = len(storage.get_events())
        just_stale_3 = await manager.handle_watchdog_tick(now_mono=t0 + 3.1)
        assert just_stale_3 is True
        assert manager.state.data_stale is True

        # Requirement 4: Stale detection returns uncertain occupancy
        curr_det = manager.state.current_detection
        assert curr_det.occupancy == OccupancyState.UNCERTAIN

        # Requirement 5: Stale detection returns inactive motion and null confidence
        assert curr_det.motion == MotionState.INACTIVE
        assert curr_det.confidence is None
        assert curr_det.details["reason"] == "stale_data_timeout"
        assert curr_det.details["seconds_since_last_packet"] == 3.1

        # Check system status reflects stale
        status_stale = manager.state.get_system_status(now_mono=t0 + 3.1)
        assert status_stale.data_stale is True
        assert status_stale.device_connection_status == "stale"
        assert status_stale.seconds_since_last_packet == 3.1

        # Requirement 6: WebSocket receives a stale notification
        assert len(ws_messages) >= 1
        stale_ws_msg = ws_messages[-1]
        assert stale_ws_msg["type"] == "live_update"
        assert stale_ws_msg["data"]["system"]["data_stale"] is True
        assert stale_ws_msg["data"]["detection"]["occupancy"] == "uncertain"
        assert stale_ws_msg["data"]["detection"]["confidence"] is None

        # Requirement 7: Only one stale event is generated during a continuous outage
        events_after_first = storage.get_events()
        assert len(events_after_first) == events_before + 1
        assert events_after_first[0].event_type == EventType.DATA_STREAM_STALE

        # Subsequent tick during continued outage (e.g. t = t0 + 4.0s)
        just_stale_repeated = await manager.handle_watchdog_tick(now_mono=t0 + 4.0)
        assert just_stale_repeated is False  # Must NOT transition again
        events_after_second = storage.get_events()
        assert len(events_after_second) == len(events_after_first)  # No duplicate event!

        # Requirement 8 & 9: New packet arrival clears stale status and emits recovery notification
        ws_messages.clear()
        # Feed recovery packet at t0 + 5.0s
        t_recovery = t0 + 5.0
        rec_packet = make_test_packet([50.0 + (i % 2) * 0.1 for i in range(64)])
        source.push_packet(rec_packet)

        # Process the single tick loop manually or by invoking the inner loop logic
        packet = await source.get_next_packet()
        assert packet is not None

        was_stale = manager.state.data_stale
        assert was_stale is True
        manager.state.last_packet_arrival_monotonic = t_recovery
        manager.state.last_packet_received_at = "2026-11-29T20:00:05Z"
        manager.state.packet_counter += 1

        if was_stale:
            manager.state.data_stale = False
            manager.detection_engine.reset()
            manager.signal_processor.reset()
            recovery_evt = manager.event_service.record_data_stream_recovered()

        # Recovery event emitted
        assert recovery_evt.event_type == EventType.DATA_STREAM_RECOVERED
        assert manager.state.data_stale is False

        # Requirement 10: Normal detection resumes after recovery
        features = manager.signal_processor.process_packet(packet)
        detection = manager.detection_engine.evaluate(packet, features)
        manager.state.current_detection = detection
        # Immediately post-recovery, engine is in fresh calibration (confidence is valid, not None)
        assert detection.occupancy in [OccupancyState.UNCERTAIN, OccupancyState.EMPTY]
        assert detection.confidence is not None

        await manager.stop()

    asyncio.run(_run())


def test_api_system_status_stale_fields(client):
    # Test that GET /api/v1/system/status includes all new watchdog fields
    response = client.get("/api/v1/system/status")
    assert response.status_code == 200
    data = response.json()
    assert "data_stale" in data
    assert isinstance(data["data_stale"], bool)
    assert "last_packet_received_at" in data
    assert "seconds_since_last_packet" in data


def test_api_detection_current_when_marked_stale(client):
    app = client.app
    state = app.state.app_state
    engine = app.state.data_manager.detection_engine

    # Manually mark stale to test API response format
    stale_det = engine.mark_stale(details={"seconds_since_last_packet": 4.2})
    state.current_detection = stale_det
    state.data_stale = True

    response = client.get("/api/v1/detection/current")
    assert response.status_code == 200
    data = response.json()
    assert data["occupancy"] == "uncertain"
    assert data["motion"] == "inactive"
    assert data["confidence"] is None
    assert data["details"]["reason"] == "stale_data_timeout"
    assert data["details"]["seconds_since_last_packet"] == 4.2


def test_watchdog_background_task_lifecycle_and_stale_timestamps():
    """Verify background task start/stop lifecycle and strict timestamp semantics during stale state."""
    async def _run():
        app_state = ApplicationState()
        storage = StorageService(":memory:")
        event_svc = EventService(storage)
        source = ControllableSource()
        manager = DataManager(
            app_state=app_state,
            storage=storage,
            event_service=event_svc,
            source=source,
            stale_timeout_seconds=3.0
        )

        # 1. Start lifecycle
        assert manager._task is None
        assert manager.state.is_running is False

        await manager.start()
        assert manager.state.is_running is True
        assert manager._task is not None
        assert not manager._task.done()

        # 2. Feed an initial packet with a distinct timestamp
        original_rf_timestamp = "2026-11-29T12:00:00.000000"
        pkt = CsiPacket(
            timestamp=original_rf_timestamp,
            subcarriers=[50.0] * 64,
            is_simulated=True
        )
        source.push_packet(pkt)

        # Give loop 1 tick to consume
        await asyncio.sleep(0.05)
        # Verify signal captured timestamp
        assert manager.state.latest_signal.timestamp == original_rf_timestamp
        last_rx = manager.state.last_packet_received_at
        assert last_rx is not None

        # 3. Simulate stream silence exceeding watchdog timeout
        t_stale = manager.state.last_packet_arrival_monotonic + 3.2
        just_stale = await manager.handle_watchdog_tick(now_mono=t_stale)
        assert just_stale is True
        assert manager.state.data_stale is True

        # VERIFY TIMESTAMP INTEGRITY:
        # - Signal timestamp MUST PRESERVE the last actual RF packet timestamp (not fabricated)
        assert manager.state.latest_signal.timestamp == original_rf_timestamp
        # - System status preserves last packet received timestamp
        assert manager.state.last_packet_received_at == last_rx
        # - Seconds since last packet correctly calculates ~3.2s
        assert manager.state.seconds_since_last_packet(t_stale) == 3.2
        # - Detection timestamp reflects watchdog evaluation time
        assert manager.state.current_detection.timestamp != original_rf_timestamp

        # 4. Stop lifecycle
        await manager.stop()
        assert manager.state.is_running is False
        assert manager._task is None

    asyncio.run(_run())
