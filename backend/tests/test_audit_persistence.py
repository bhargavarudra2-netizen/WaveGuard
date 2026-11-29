import pytest
import asyncio
from backend.app.services.storage import StorageService
from backend.app.models.schemas import EventType, OccupancyState, MotionState
from backend.app.services.data_manager import DataManager
from backend.app.core.state import ApplicationState
from backend.app.services.event_service import EventService


def test_sqlite_persistence_across_restarts(tmp_path):
    db_file = tmp_path / "persistent_waveguard.db"

    # Session 1: Write records
    storage1 = StorageService(db_file)
    storage1.add_event(EventType.DEVICE_CONNECTED, "Device online", "2026-11-29T20:00:00Z")
    storage1.add_detection_record("2026-11-29T20:00:01Z", OccupancyState.OCCUPIED, MotionState.ACTIVE, 0.95, True)

    # Session 2: Reopen storage service pointing to same SQLite file
    storage2 = StorageService(db_file)
    events = storage2.get_events(limit=10)
    history = storage2.get_detection_history(limit=10)

    assert len(events) == 1
    assert events[0].event_type == EventType.DEVICE_CONNECTED
    assert events[0].description == "Device online"

    assert len(history) == 1
    assert history[0].occupancy == OccupancyState.OCCUPIED
    assert history[0].motion == MotionState.ACTIVE
    assert history[0].confidence == 0.95


def test_concurrent_start_stop_idempotency():
    async def _run():
        app_state = ApplicationState()
        storage = StorageService(":memory:")
        event_svc = EventService(storage)
        manager = DataManager(app_state, storage, event_svc)

        # Fire 5 concurrent starts
        results = await asyncio.gather(
            manager.start(),
            manager.start(),
            manager.start(),
            manager.start(),
            manager.start()
        )
        assert all(results)
        assert manager.state.is_running is True
        assert manager._task is not None

        # Fire 5 concurrent stops
        stop_results = await asyncio.gather(
            manager.stop(),
            manager.stop(),
            manager.stop(),
            manager.stop(),
            manager.stop()
        )
        assert all(stop_results)
        assert manager.state.is_running is False
        assert manager._task is None

    asyncio.run(_run())
