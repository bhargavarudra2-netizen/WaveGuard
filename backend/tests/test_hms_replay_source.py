import asyncio
import json
from pathlib import Path
import pytest

from backend.app.sources.hms_replay_source import HmsReplaySource
from backend.tests.test_hms_parser import make_valid_sample_dict


def test_replay_source_ordering_timing_and_labelling(tmp_path: Path):
    s1 = make_valid_sample_dict(ts_ms=1000, motion_status=False, motion_state=0, state_name="IDLE")
    s2 = make_valid_sample_dict(ts_ms=1100, motion_status=True, motion_state=1, state_name="ACTIVE")
    s3 = make_valid_sample_dict(ts_ms=1200, motion_status=False, motion_state=2, state_name="DEBOUNCE_ACTIVE")

    log_file = tmp_path / "hms_sample.log"
    log_file.write_text(
        "\n".join([
            "I (100) boot: banner",
            'HMS:{"type":"hello","transport":"stdio","target":"esp32s3","stream_period_ms":50}',
            "HMS:{broken json line",
            f"HMS:{json.dumps(s1)}",
            f"HMS:{json.dumps(s2)}",
            "WAVEGUARD: random log line",
            f"HMS:{json.dumps(s3)}",
        ]),
        encoding="utf-8",
    )

    async def _run():
        src = HmsReplaySource(file_path=log_file, speed=10.0)
        assert src.total_samples == 3
        assert await src.connect() is True

        p1 = await src.get_next_packet()
        p2 = await src.get_next_packet()
        p3 = await src.get_next_packet()
        p4 = await src.get_next_packet()

        assert p1 is not None and p2 is not None and p3 is not None
        assert p4 is None
        assert src.is_completed is True

        # Original ordering preserved
        assert [p1.packet_id, p2.packet_id, p3.packet_id] == [1000, 1100, 1200]
        assert [
            p1.metadata["hms_sample"]["motion_status"],
            p2.metadata["hms_sample"]["motion_status"],
            p3.metadata["hms_sample"]["motion_status"],
        ] == [False, True, False]

        # Strict replay / simulated labelling (never hardware live)
        assert p1.is_simulated is True
        assert p1.metadata["source_mode"] == "replay"
        info = src.get_source_info()
        assert info["type"] == "replay"
        assert info["is_simulated"] is True
        assert info["malformed_hms_lines"] == 1
        assert info["replay_state"] == "completed"

        await src.disconnect()

    asyncio.run(_run())


def test_replay_source_stop_mid_playback(tmp_path: Path):
    samples = [
        f"HMS:{json.dumps(make_valid_sample_dict(ts_ms=1000 + i * 200))}"
        for i in range(10)
    ]
    log_file = tmp_path / "long.log"
    log_file.write_text("\n".join(samples), encoding="utf-8")

    async def _run():
        src = HmsReplaySource(file_path=log_file, speed=1.0)
        await src.connect()
        first = await src.get_next_packet()
        assert first is not None
        await src.disconnect()
        assert src.is_connected() is False
        assert await src.get_next_packet() is None

    asyncio.run(_run())


def test_replay_source_empty_and_invalid_files(tmp_path: Path):
    empty_file = tmp_path / "empty.txt"
    empty_file.write_text("", encoding="utf-8")
    with pytest.raises(ValueError):
        HmsReplaySource(file_path=empty_file)

    no_hms_file = tmp_path / "no_hms.txt"
    no_hms_file.write_text("I (10) boot: hello\nHMS:{invalid\n", encoding="utf-8")
    with pytest.raises(ValueError):
        HmsReplaySource(file_path=no_hms_file)

    with pytest.raises(FileNotFoundError):
        HmsReplaySource(file_path=tmp_path / "does_not_exist.txt")
