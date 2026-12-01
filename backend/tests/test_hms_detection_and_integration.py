import asyncio
import json
from pathlib import Path

from backend.app.core.state import ApplicationState
from backend.app.models.schemas import (
    EventType,
    MotionLabel,
    MotionState,
    OccupancyState,
    PresenceState,
)
from backend.app.services.data_manager import DataManager
from backend.app.services.detection_engine import DetectionEngine
from backend.app.services.event_service import EventService
from backend.app.services.storage import StorageService
from backend.app.simulation.base import CsiPacket
from backend.app.sources.hms_parser import HmsSample
from backend.tests.test_hms_parser import make_valid_sample_dict
from backend.tests.test_watchdog import ControllableSource


def test_hms_detection_semantics_strict_presence_separation():
    engine = DetectionEngine()

    # 1. Motion active while training thresholds invalid -> Presence MUST stay UNKNOWN
    s_active = HmsSample(**{k: v for k, v in make_valid_sample_dict(
        motion_status=True,
        train_thresholds_valid=False,
        presence_ready=True,
        presence_someone_status=False,
    ).items() if k != "type"})
    det1 = engine.evaluate_hms(s_active, data_source="hardware", is_simulated=False)
    assert det1.motion == MotionState.ACTIVE
    assert det1.motion_state == MotionLabel.ACTIVE
    assert det1.presence_state == PresenceState.UNKNOWN
    assert det1.occupancy == OccupancyState.UNCERTAIN
    assert det1.confidence is None
    assert det1.is_simulated is False

    # 2. Motion inactive while training thresholds invalid -> Presence stays UNKNOWN
    s_inactive = HmsSample(**{k: v for k, v in make_valid_sample_dict(
        motion_status=False,
        motion_state=0,
        state_name="IDLE",
        train_thresholds_valid=False,
    ).items() if k != "type"})
    det2 = engine.evaluate_hms(s_inactive, data_source="replay", is_simulated=True)
    assert det2.motion == MotionState.INACTIVE
    assert det2.motion_state == MotionLabel.INACTIVE
    assert det2.presence_state == PresenceState.UNKNOWN
    assert det2.occupancy == OccupancyState.UNCERTAIN
    assert det2.confidence is None
    assert det2.is_simulated is True

    # 3. Valid calibration + absent
    s_absent = HmsSample(**{k: v for k, v in make_valid_sample_dict(
        motion_status=False,
        train_thresholds_valid=True,
        presence_ready=True,
        presence_someone_status=False,
    ).items() if k != "type"})
    det3 = engine.evaluate_hms(s_absent, data_source="hardware", is_simulated=False)
    assert det3.presence_state == PresenceState.ABSENT
    assert det3.occupancy == OccupancyState.EMPTY

    # 4. Valid calibration + present (stationary)
    s_present = HmsSample(**{k: v for k, v in make_valid_sample_dict(
        motion_status=False,
        train_thresholds_valid=True,
        presence_ready=True,
        presence_someone_status=True,
    ).items() if k != "type"})
    det4 = engine.evaluate_hms(s_present, data_source="hardware", is_simulated=False)
    assert det4.motion == MotionState.INACTIVE
    assert det4.presence_state == PresenceState.PRESENT
    assert det4.occupancy == OccupancyState.OCCUPIED


def test_hms_stale_and_recovery_semantics():
    async def _run():
        app_state = ApplicationState()
        app_state.data_source_type = "hardware"
        storage = StorageService(":memory:")
        event_svc = EventService(storage)
        source = ControllableSource()
        manager = DataManager(
            app_state=app_state,
            storage=storage,
            event_service=event_svc,
            source=source,
            stale_timeout_seconds=3.0,
        )
        manager.state.data_source_type = "hardware"

        ws_frames = []

        async def on_broadcast(msg_type: str, data: dict):
            ws_frames.append({"type": msg_type, "data": data})

        manager.set_broadcast_callback(on_broadcast)
        await manager.start()
        manager.state.data_source_type = "hardware"

        t0 = 200.0
        manager.state.last_packet_arrival_monotonic = t0
        manager.state.latest_signal.packet_rate_hz = 20.0

        # Force stale after 3.2s silence
        triggered = await manager.handle_watchdog_tick(now_mono=t0 + 3.2)
        assert triggered is True
        assert manager.state.data_stale is True
        assert manager.state.current_detection.motion == MotionState.UNKNOWN
        assert manager.state.current_detection.motion_state == MotionLabel.UNKNOWN
        assert manager.state.current_detection.presence_state == PresenceState.UNKNOWN
        assert manager.state.current_detection.confidence is None
        assert manager.state.latest_signal.packet_rate_hz == 0.0

        # Verify WebSocket received stale notification
        assert len(ws_frames) >= 1
        assert ws_frames[-1]["data"]["system"]["data_stale"] is True
        assert ws_frames[-1]["data"]["detection"]["motion_state"] == "UNKNOWN"

        # Simulate recovery with valid HMS packet
        sample = make_valid_sample_dict(motion_status=True, train_thresholds_valid=False)
        del sample["type"]
        hms_pkt = CsiPacket(
            mac=sample["mac"],
            rssi=None,
            subcarriers=[],
            is_simulated=False,
            metadata={"source_mode": "hardware", "hms_sample": sample},
        )
        source.push_packet(hms_pkt)
        await asyncio.sleep(0.05)

        # Verify recovered
        assert manager.state.data_stale is False
        assert manager.state.current_detection.motion == MotionState.ACTIVE
        assert manager.state.current_detection.presence_state == PresenceState.UNKNOWN
        events = [e.event_type for e in storage.get_events(limit=20)]
        assert EventType.DATA_STREAM_STALE in events
        assert EventType.DATA_STREAM_RECOVERED in events

        await manager.stop()

    asyncio.run(_run())


def test_api_replay_and_websocket_integration(client, tmp_path: Path):
    # Create a quick HMS capture with inactive -> active -> inactive transitions
    lines = [
        f"HMS:{json.dumps(make_valid_sample_dict(ts_ms=1000, motion_status=False, motion_state=0, state_name='IDLE'))}",
        f"HMS:{json.dumps(make_valid_sample_dict(ts_ms=1050, motion_status=True, motion_state=1, state_name='ACTIVE'))}",
        f"HMS:{json.dumps(make_valid_sample_dict(ts_ms=1100, motion_status=True, motion_state=1, state_name='ACTIVE'))}",
        f"HMS:{json.dumps(make_valid_sample_dict(ts_ms=1150, motion_status=False, motion_state=0, state_name='IDLE'))}",
    ]
    capture = tmp_path / "integration_hms.txt"
    capture.write_text("\n".join(lines), encoding="utf-8")

    with client.websocket_connect("/ws/live") as ws:
        initial = json.loads(ws.receive_text())
        assert initial["type"] == "initial_state"

        # Switch to replay via REST
        res = client.post(
            "/api/v1/system/source",
            json={
                "source": "replay",
                "replay_file": str(capture),
                "replay_speed": 10.0,
                "replay_loop": False,
                "auto_start": True,
            },
        )
        assert res.status_code == 200
        body = res.json()
        assert body["data_source"] == "replay"
        assert body["device_connection_status"] == "replay"

        # Collect WebSocket messages to verify live_update carries HMS telemetry & motion transitions
        seen_hms = False
        seen_active = False
        for _ in range(20):
            msg = json.loads(ws.receive_text())
            if msg["type"] == "live_update":
                sig = msg["data"].get("signal", {})
                det = msg["data"].get("detection", {})
                if sig.get("hms_telemetry") is not None:
                    seen_hms = True
                    assert sig["data_source"] == "replay"
                    assert sig["is_simulated"] is True
                if det.get("motion_state") == "ACTIVE":
                    seen_active = True
                    # Presence MUST remain UNKNOWN when train_thresholds_valid is False
                    assert det.get("presence_state") == "UNKNOWN"
            if seen_hms and seen_active:
                break

        assert seen_hms is True
        assert seen_active is True

    # Test ports & replay files endpoints
    ports_res = client.get("/api/v1/device/ports")
    assert ports_res.status_code == 200
    assert "ports" in ports_res.json()

    files_res = client.get("/api/v1/system/replay/files")
    assert files_res.status_code == 200
    assert "files" in files_res.json()

    # Test unavailable hardware port handles gracefully without 500 error
    hw_res = client.post(
        "/api/v1/system/source",
        json={"source": "hardware", "serial_port": "COM250", "baudrate": 921600, "auto_start": True},
    )
    assert hw_res.status_code == 200
    hw_data = hw_res.json()
    assert hw_data["data_source"] == "hardware"
    assert hw_data["device_connection_status"] == "disconnected"

    # Switch cleanly back to simulated mode
    sim_res = client.post("/api/v1/system/source", json={"source": "simulated", "auto_start": True})
    assert sim_res.status_code == 200
    assert sim_res.json()["data_source"] == "simulated"
