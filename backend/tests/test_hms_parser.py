import json
from pathlib import Path

from backend.app.sources.hms_parser import (
    HmsControlMessage,
    HmsSample,
    parse_hms_line,
    parse_hms_sample,
    read_text_lines_auto_encoding,
)


def make_valid_sample_dict(**overrides):
    base = {
        "type": "sample",
        "ts_ms": 48859,
        "peer": "AP",
        "mac": "aa:d2:06:6d:a1:40",
        "motion_status": True,
        "motion_state": 1,
        "jitter_value": 0.050157,
        "wander_value": 0.0,
        "presence_ready": True,
        "presence_wander_average": 0.0,
        "presence_someone_threshold": 0.0,
        "presence_someone_status": False,
        "train_wander_threshold": 0.0,
        "train_jitter_threshold": 0.0,
        "train_thresholds_valid": False,
        "train_status": 0,
        "train_status_name": "NONE",
        "train_last_action": 0,
        "train_last_action_name": "IDLE",
        "train_sample_count": 0,
        "train_background_count": 0,
        "train_background_avg": 0.0,
        "train_last_basis_wander": 0.0,
        "smooth_scaled": 2970670,
        "enter_level_scaled": 2610351,
        "exit_level_scaled": 2202399,
        "state": 2,
        "state_name": "ACTIVE",
        "init_stage": 2,
        "init_stage_name": "STABLE",
    }
    base.update(overrides)
    return base


def test_parse_valid_hms_sample():
    payload = make_valid_sample_dict()
    line = f"\ufeffHMS:{json.dumps(payload)}\r\n"
    sample = parse_hms_sample(line)
    assert isinstance(sample, HmsSample)
    assert sample.ts_ms == 48859
    assert sample.peer == "AP"
    assert sample.mac == "aa:d2:06:6d:a1:40"
    assert sample.motion_status is True
    assert sample.motion_state == 1
    assert sample.jitter_value == 0.050157
    assert sample.smooth_scaled == 2970670
    assert sample.train_thresholds_valid is False
    assert sample.state_name == "ACTIVE"


def test_parse_valid_hms_control_messages():
    hello_line = 'HMS:{"type":"hello","transport":"stdio","target":"esp32s3","stream_period_ms":50}'
    res = parse_hms_line(hello_line)
    assert isinstance(res, HmsControlMessage)
    assert res.msg_type == "hello"
    assert parse_hms_sample(hello_line) is None


def test_ignore_non_hms_and_empty_lines():
    assert parse_hms_line("") is None
    assert parse_hms_line("   \n") is None
    assert parse_hms_line("I (24) boot: ESP-IDF v5.5.6") is None
    assert parse_hms_line("I (48859) WAVEGUARD: MOTION ACTIVE | AP=aa:d2:06:6d:a1:40") is None
    assert parse_hms_line("not prefixed HMS:{}") is None


def test_reject_invalid_json_and_truncated_lines():
    assert parse_hms_sample("HMS:") is None
    assert parse_hms_sample("HMS:{not valid json") is None
    assert parse_hms_sample('HMS:{"type":"sample","ts_ms":100') is None
    assert parse_hms_sample('HMS:["not", "a", "dict"]') is None


def test_reject_missing_fields():
    payload = make_valid_sample_dict()
    del payload["jitter_value"]
    assert parse_hms_sample(f"HMS:{json.dumps(payload)}") is None


def test_reject_incorrect_types():
    # String instead of bool
    bad_bool = make_valid_sample_dict(motion_status="true")
    assert parse_hms_sample(f"HMS:{json.dumps(bad_bool)}") is None

    # Bool instead of int (Python bool is subclass of int; parser must reject!)
    bad_int = make_valid_sample_dict(ts_ms=True)
    assert parse_hms_sample(f"HMS:{json.dumps(bad_int)}") is None

    # Non-finite float
    bad_float_line = f"HMS:{json.dumps(make_valid_sample_dict())}".replace("0.050157", "NaN")
    assert parse_hms_sample(bad_float_line) is None

    # Negative timestamp
    neg_ts = make_valid_sample_dict(ts_ms=-5)
    assert parse_hms_sample(f"HMS:{json.dumps(neg_ts)}") is None


def test_read_utf16le_capture_auto_encoding(tmp_path: Path):
    sample_line = f"HMS:{json.dumps(make_valid_sample_dict())}"
    log_path = tmp_path / "capture_utf16.txt"
    log_path.write_text(f"I (10) boot: ok\n{sample_line}\n", encoding="utf-16")

    lines = read_text_lines_auto_encoding(log_path)
    parsed = [parse_hms_sample(l) for l in lines]
    valid = [p for p in parsed if p is not None]
    assert len(valid) == 1
    assert valid[0].mac == "aa:d2:06:6d:a1:40"
