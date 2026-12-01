import json
import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

HMS_PREFIX = "HMS:"


def _is_strict_bool(val: Any) -> bool:
    return isinstance(val, bool)


def _is_strict_int(val: Any) -> bool:
    return isinstance(val, int) and not isinstance(val, bool)


def _is_finite_number(val: Any) -> bool:
    return (
        isinstance(val, (int, float))
        and not isinstance(val, bool)
        and math.isfinite(float(val))
    )


def _is_nonempty_str(val: Any) -> bool:
    return isinstance(val, str) and len(val.strip()) > 0


@dataclass
class HmsSample:
    """Validated ESP32-S3 wifi_sensing_demo HMS sample telemetry."""

    ts_ms: int
    peer: str
    mac: str
    motion_status: bool
    motion_state: int
    jitter_value: float
    wander_value: float
    presence_ready: bool
    presence_wander_average: float
    presence_someone_threshold: float
    presence_someone_status: bool
    train_wander_threshold: float
    train_jitter_threshold: float
    train_thresholds_valid: bool
    train_status: int
    train_status_name: str
    train_last_action: int
    train_last_action_name: str
    train_sample_count: int
    train_background_count: int
    train_background_avg: float
    train_last_basis_wander: float
    smooth_scaled: int
    enter_level_scaled: int
    exit_level_scaled: int
    state: int
    state_name: str
    init_stage: int
    init_stage_name: str

    def to_dict(self) -> Dict[str, Any]:
        return {
            "ts_ms": self.ts_ms,
            "peer": self.peer,
            "mac": self.mac,
            "motion_status": self.motion_status,
            "motion_state": self.motion_state,
            "jitter_value": self.jitter_value,
            "wander_value": self.wander_value,
            "presence_ready": self.presence_ready,
            "presence_wander_average": self.presence_wander_average,
            "presence_someone_threshold": self.presence_someone_threshold,
            "presence_someone_status": self.presence_someone_status,
            "train_wander_threshold": self.train_wander_threshold,
            "train_jitter_threshold": self.train_jitter_threshold,
            "train_thresholds_valid": self.train_thresholds_valid,
            "train_status": self.train_status,
            "train_status_name": self.train_status_name,
            "train_last_action": self.train_last_action,
            "train_last_action_name": self.train_last_action_name,
            "train_sample_count": self.train_sample_count,
            "train_background_count": self.train_background_count,
            "train_background_avg": self.train_background_avg,
            "train_last_basis_wander": self.train_last_basis_wander,
            "smooth_scaled": self.smooth_scaled,
            "enter_level_scaled": self.enter_level_scaled,
            "exit_level_scaled": self.exit_level_scaled,
            "state": self.state,
            "state_name": self.state_name,
            "init_stage": self.init_stage,
            "init_stage_name": self.init_stage_name,
        }


@dataclass
class HmsControlMessage:
    """Non-sample HMS metadata/control frame (hello, config, runtime, ack, error)."""

    msg_type: str
    payload: Dict[str, Any]


HmsParseResult = Union[HmsSample, HmsControlMessage]


_REQUIRED_SAMPLE_BOOLS = (
    "motion_status",
    "presence_ready",
    "presence_someone_status",
    "train_thresholds_valid",
)

_REQUIRED_SAMPLE_INTS = (
    "ts_ms",
    "motion_state",
    "train_status",
    "train_last_action",
    "train_sample_count",
    "train_background_count",
    "smooth_scaled",
    "enter_level_scaled",
    "exit_level_scaled",
    "state",
    "init_stage",
)

_REQUIRED_SAMPLE_FLOATS = (
    "jitter_value",
    "wander_value",
    "presence_wander_average",
    "presence_someone_threshold",
    "train_wander_threshold",
    "train_jitter_threshold",
    "train_background_avg",
    "train_last_basis_wander",
)

_REQUIRED_SAMPLE_STRS = (
    "peer",
    "mac",
    "train_status_name",
    "train_last_action_name",
    "state_name",
    "init_stage_name",
)


def parse_hms_line(line: str) -> Optional[HmsParseResult]:
    """
    Parse a single serial or log line prefixed with `HMS:`.

    Safely ignores non-HMS lines, empty lines, malformed JSON, missing fields,
    and wrong field types by returning None instead of raising.
    """
    if not isinstance(line, str):
        return None

    cleaned = line.lstrip("\ufeff").strip()
    if not cleaned or not cleaned.startswith(HMS_PREFIX):
        return None

    json_body = cleaned[len(HMS_PREFIX):].strip()
    if not json_body:
        return None

    try:
        payload = json.loads(json_body)
    except (ValueError, TypeError):
        return None

    if not isinstance(payload, dict):
        return None

    msg_type = payload.get("type")
    if not isinstance(msg_type, str) or not msg_type:
        return None

    if msg_type != "sample":
        return HmsControlMessage(msg_type=msg_type, payload=payload)

    # Validate required sample fields and strict types
    for field_name in _REQUIRED_SAMPLE_BOOLS:
        if field_name not in payload or not _is_strict_bool(payload[field_name]):
            return None

    for field_name in _REQUIRED_SAMPLE_INTS:
        if field_name not in payload or not _is_strict_int(payload[field_name]):
            return None

    for field_name in _REQUIRED_SAMPLE_FLOATS:
        if field_name not in payload or not _is_finite_number(payload[field_name]):
            return None

    for field_name in _REQUIRED_SAMPLE_STRS:
        if field_name not in payload or not _is_nonempty_str(payload[field_name]):
            return None

    if payload["ts_ms"] < 0 or payload["train_sample_count"] < 0 or payload["train_background_count"] < 0:
        return None

    return HmsSample(
        ts_ms=payload["ts_ms"],
        peer=payload["peer"].strip(),
        mac=payload["mac"].strip(),
        motion_status=payload["motion_status"],
        motion_state=payload["motion_state"],
        jitter_value=float(payload["jitter_value"]),
        wander_value=float(payload["wander_value"]),
        presence_ready=payload["presence_ready"],
        presence_wander_average=float(payload["presence_wander_average"]),
        presence_someone_threshold=float(payload["presence_someone_threshold"]),
        presence_someone_status=payload["presence_someone_status"],
        train_wander_threshold=float(payload["train_wander_threshold"]),
        train_jitter_threshold=float(payload["train_jitter_threshold"]),
        train_thresholds_valid=payload["train_thresholds_valid"],
        train_status=payload["train_status"],
        train_status_name=payload["train_status_name"].strip(),
        train_last_action=payload["train_last_action"],
        train_last_action_name=payload["train_last_action_name"].strip(),
        train_sample_count=payload["train_sample_count"],
        train_background_count=payload["train_background_count"],
        train_background_avg=float(payload["train_background_avg"]),
        train_last_basis_wander=float(payload["train_last_basis_wander"]),
        smooth_scaled=payload["smooth_scaled"],
        enter_level_scaled=payload["enter_level_scaled"],
        exit_level_scaled=payload["exit_level_scaled"],
        state=payload["state"],
        state_name=payload["state_name"].strip(),
        init_stage=payload["init_stage"],
        init_stage_name=payload["init_stage_name"].strip(),
    )


def parse_hms_sample(line: str) -> Optional[HmsSample]:
    """Parse a line and return an HmsSample only if it is a valid `type='sample'` frame."""
    parsed = parse_hms_line(line)
    if isinstance(parsed, HmsSample):
        return parsed
    return None


def detect_text_encoding(raw_head: bytes) -> str:
    """Detect common Windows/IDF serial capture encodings (UTF-16LE/BE, UTF-8-SIG, UTF-8)."""
    if raw_head.startswith(b"\xff\xfe"):
        return "utf-16"
    if raw_head.startswith(b"\xfe\xff"):
        return "utf-16"
    if raw_head.startswith(b"\xef\xbb\xbf"):
        return "utf-8-sig"
    # Heuristic for BOM-less UTF-16LE ASCII logs (every second byte is NUL)
    if len(raw_head) >= 4 and raw_head[1:2] == b"\x00" and raw_head[3:4] == b"\x00":
        return "utf-16-le"
    return "utf-8"


def read_text_lines_auto_encoding(file_path: Union[str, Path]) -> List[str]:
    """Read lines from a saved serial capture handling UTF-16LE, UTF-8-SIG, and UTF-8."""
    path = Path(file_path)
    raw = path.read_bytes()
    if not raw:
        return []
    encoding = detect_text_encoding(raw[:64])
    text = raw.decode(encoding, errors="replace")
    return text.splitlines()
