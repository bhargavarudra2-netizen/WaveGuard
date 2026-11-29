import pytest
import asyncio
from backend.app.simulation.source import CsiSimulatorSource
from backend.app.simulation.base import CsiPacket
from backend.app.services.signal_processor import CsiSignalProcessor
from backend.app.services.detection_engine import DetectionEngine
from backend.app.services.storage import StorageService
from backend.app.services.event_service import EventService
from backend.app.models.schemas import OccupancyState, MotionState, EventType


def test_csi_simulator_scenarios():
    async def _run():
        sim = CsiSimulatorSource(subcarriers_count=64, seed=123)
        await sim.connect()
        assert sim.is_connected() is True

        # 1. Test Empty mode
        sim.set_mode("empty")
        pkt_empty = await sim.get_next_packet()
        assert pkt_empty is not None
        assert pkt_empty.is_simulated is True
        assert len(pkt_empty.subcarriers) == 64
        assert pkt_empty.metadata["simulation_mode"] == "empty"

        # 2. Test Stationary mode
        sim.set_mode("stationary")
        pkt_stat = await sim.get_next_packet()
        assert pkt_stat is not None
        assert pkt_stat.metadata["simulation_mode"] == "stationary"

        # 3. Test Movement mode
        sim.set_mode("movement")
        pkt_mov = await sim.get_next_packet()
        assert pkt_mov is not None
        assert pkt_mov.metadata["simulation_mode"] == "movement"

        await sim.disconnect()
        assert sim.is_connected() is False

    asyncio.run(_run())


def test_signal_processor():
    processor = CsiSignalProcessor(window_size=10)

    # Process steady synthetic packets
    features = None
    for i in range(5):
        pkt = CsiPacket(
            subcarriers=[50.0 + (j % 5) for j in range(64)],
            is_simulated=True
        )
        features = processor.process_packet(pkt)

    assert features is not None
    assert features.subcarrier_count == 64
    assert features.mean_amplitude > 40.0
    assert features.variance >= 0.0


def test_detection_engine_differentiation():
    """
    Verify detection engine differentiates between:
    - Empty room (occupancy: empty, motion: inactive)
    - Stationary presence (occupancy: occupied, motion: inactive)
    - Active movement (occupancy: occupied, motion: active)
    """
    async def _run():
        engine = DetectionEngine()
        processor = CsiSignalProcessor(window_size=10)

        # 1. Feed low-noise packets (Empty Room)
        sim_empty = CsiSimulatorSource(subcarriers_count=64, seed=42, mode="empty")
        await sim_empty.connect()
        res_empty = None
        for _ in range(12):
            pkt = await sim_empty.get_next_packet()
            feats = processor.process_packet(pkt)
            res_empty = engine.evaluate(pkt, feats)

        assert res_empty.occupancy == OccupancyState.EMPTY
        assert res_empty.motion == MotionState.INACTIVE

        # 2. Feed stationary presence packets (Stationary Presence)
        sim_stat = CsiSimulatorSource(subcarriers_count=64, seed=42, mode="stationary")
        await sim_stat.connect()
        res_stat = None
        for _ in range(12):
            pkt = await sim_stat.get_next_packet()
            feats = processor.process_packet(pkt)
            res_stat = engine.evaluate(pkt, feats)

        # Stationary person generates occupancy but no active motion
        assert res_stat.occupancy == OccupancyState.OCCUPIED
        assert res_stat.motion == MotionState.INACTIVE

        # 3. Feed active movement packets (Active Human Movement)
        sim_mov = CsiSimulatorSource(subcarriers_count=64, seed=42, mode="movement")
        await sim_mov.connect()
        res_mov = None
        for _ in range(12):
            pkt = await sim_mov.get_next_packet()
            feats = processor.process_packet(pkt)
            res_mov = engine.evaluate(pkt, feats)

        assert res_mov.occupancy == OccupancyState.OCCUPIED
        assert res_mov.motion == MotionState.ACTIVE

    asyncio.run(_run())


def test_event_service_and_storage(tmp_path):
    db_file = tmp_path / "test_events.db"
    storage = StorageService(db_file)
    event_svc = EventService(storage)

    captured = []
    event_svc.add_listener(lambda e: captured.append(e))

    # Test transitions: empty -> occupied + active motion
    t1 = event_svc.check_state_transitions(OccupancyState.EMPTY, MotionState.INACTIVE)
    assert len(t1) == 0  # Initial baseline set

    t2 = event_svc.check_state_transitions(OccupancyState.OCCUPIED, MotionState.ACTIVE)
    assert len(t2) == 2  # motion_started and occupancy_changed

    event_types = [e.event_type for e in t2]
    assert EventType.MOTION_STARTED in event_types
    assert EventType.OCCUPANCY_CHANGED in event_types

    # Verify captured in listener
    assert len(captured) == 2

    # Verify stored in SQLite
    events_in_db = storage.get_events(limit=10)
    assert len(events_in_db) == 2
