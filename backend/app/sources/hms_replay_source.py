import asyncio
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, List, Optional, Union

from ..core.config import settings
from ..simulation.base import BaseCsiSource, CsiPacket
from .hms_parser import (
    HmsControlMessage,
    HmsSample,
    parse_hms_line,
    read_text_lines_auto_encoding,
)


def resolve_replay_path(file_path: Union[str, Path]) -> Path:
    """Resolve a replay file path safely (relative to workspace root or explicit path)."""
    candidate = Path(file_path)
    if candidate.is_absolute():
        return candidate
    workspace_candidate = (settings.WORKSPACE_DIR / candidate).resolve()
    if workspace_candidate.exists():
        return workspace_candidate
    return candidate.resolve()


def discover_hms_replay_files(search_root: Optional[Path] = None) -> List[Dict[str, Any]]:
    """
    Scan common workspace locations for saved logs containing `HMS:` lines.
    Does not hardcode any machine-specific absolute path.
    """
    root = search_root or settings.WORKSPACE_DIR
    results: List[Dict[str, Any]] = []
    seen_paths = set()

    patterns = ("*.txt", "*.log", "*.jsonl")
    skip_dirs = {"node_modules", ".git", "venv", ".venv", "__pycache__", "build", "managed_components", "dist"}

    def _scan_dir(directory: Path, depth: int = 0) -> None:
        if depth > 4 or not directory.exists() or not directory.is_dir():
            return
        try:
            for entry in directory.iterdir():
                if entry.is_dir():
                    if entry.name not in skip_dirs and not entry.name.startswith("."):
                        _scan_dir(entry, depth + 1)
                elif entry.is_file() and any(entry.match(pat) for pat in patterns):
                    resolved = str(entry.resolve())
                    if resolved in seen_paths:
                        continue
                    try:
                        # Quick check for HMS: marker in first 256 KB
                        raw = entry.read_bytes()[:262144]
                        if b"HMS:" in raw or b"H\x00M\x00S\x00:\x00" in raw:
                            seen_paths.add(resolved)
                            try:
                                rel = str(entry.resolve().relative_to(root.resolve())).replace("\\", "/")
                            except ValueError:
                                rel = entry.name
                            results.append({
                                "name": entry.name,
                                "path": rel,
                                "size_bytes": entry.stat().st_size,
                            })
                    except Exception:
                        continue
        except Exception:
            return

    _scan_dir(root)
    results.sort(key=lambda item: item["path"])
    return results


class HmsReplaySource(BaseCsiSource):
    """
    Deterministic replay source reading saved ESP32-S3 `HMS:` log files.

    Preserves original sample ordering and firmware `ts_ms` timing (scaled by speed),
    while clearly labelling every telemetry frame as REPLAY / SIMULATED.
    """

    def __init__(
        self,
        file_path: Union[str, Path],
        speed: float = 1.0,
        loop: bool = False,
        max_step_seconds: float = 2.0,
    ):
        self.raw_file_path = str(file_path)
        self.resolved_path: Path = resolve_replay_path(file_path)
        self.speed: float = max(0.05, float(speed))
        self.loop: bool = bool(loop)
        self.max_step_seconds: float = max(0.05, float(max_step_seconds))

        self._samples: List[HmsSample] = []
        self._device_mac: Optional[str] = None
        self._peer_name: Optional[str] = None
        self._target_chip: str = "esp32s3"
        self._stream_period_ms: Optional[int] = None
        self._ignored_lines: int = 0
        self._malformed_hms_lines: int = 0
        self._total_lines: int = 0

        self._index: int = 0
        self._prev_ts_ms: Optional[int] = None
        self._connected: bool = False
        self._completed: bool = False
        self._packets_emitted: int = 0
        self._last_error: Optional[str] = None

        self._load_file()

    def _load_file(self) -> None:
        if not self.resolved_path.exists() or not self.resolved_path.is_file():
            raise FileNotFoundError(f"Replay file not found: {self.raw_file_path}")

        lines = read_text_lines_auto_encoding(self.resolved_path)
        self._total_lines = len(lines)
        self._samples = []
        self._ignored_lines = 0
        self._malformed_hms_lines = 0

        for line in lines:
            cleaned = line.lstrip("\ufeff").strip()
            if not cleaned or not cleaned.startswith("HMS:"):
                if cleaned:
                    self._ignored_lines += 1
                continue

            parsed = parse_hms_line(cleaned)
            if parsed is None:
                self._malformed_hms_lines += 1
                continue

            if isinstance(parsed, HmsControlMessage):
                if parsed.msg_type == "hello":
                    if isinstance(parsed.payload.get("target"), str):
                        self._target_chip = parsed.payload["target"]
                    if isinstance(parsed.payload.get("stream_period_ms"), int):
                        self._stream_period_ms = parsed.payload["stream_period_ms"]
                elif parsed.msg_type == "config":
                    if isinstance(parsed.payload.get("mac"), str):
                        self._device_mac = parsed.payload["mac"]
                    if isinstance(parsed.payload.get("peer"), str):
                        self._peer_name = parsed.payload["peer"]
                continue

            self._samples.append(parsed)
            if self._device_mac is None:
                self._device_mac = parsed.mac
            if self._peer_name is None:
                self._peer_name = parsed.peer

        if not self._samples:
            raise ValueError(
                f"Replay file '{self.raw_file_path}' contains no valid HMS sample frames."
            )

    @property
    def total_samples(self) -> int:
        return len(self._samples)

    @property
    def current_index(self) -> int:
        return self._index

    @property
    def is_completed(self) -> bool:
        return self._completed

    def set_speed(self, speed: float) -> None:
        self.speed = max(0.05, float(speed))

    async def connect(self) -> bool:
        if not self._samples:
            self._connected = False
            self._last_error = "No valid HMS samples loaded."
            return False
        self._index = 0
        self._prev_ts_ms = None
        self._completed = False
        self._packets_emitted = 0
        self._last_error = None
        self._connected = True
        return True

    async def disconnect(self) -> None:
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected

    async def get_next_packet(self) -> Optional[CsiPacket]:
        if not self._connected:
            return None

        if self._index >= len(self._samples):
            if self.loop:
                self._index = 0
                self._prev_ts_ms = None
            else:
                self._completed = True
                return None

        sample = self._samples[self._index]

        # Pace replay using firmware timestamps scaled by replay speed
        if self._prev_ts_ms is not None:
            delta_ms = sample.ts_ms - self._prev_ts_ms
            if delta_ms <= 0:
                raw_delay = (self._stream_period_ms or 50) / 1000.0
            else:
                raw_delay = min(delta_ms / 1000.0, self.max_step_seconds)
            sleep_seconds = max(0.005, raw_delay / self.speed)
            await asyncio.sleep(sleep_seconds)
            if not self._connected:
                return None
        else:
            # Yield briefly on first frame
            await asyncio.sleep(0.01)
            if not self._connected:
                return None

        self._prev_ts_ms = sample.ts_ms
        self._index += 1
        self._packets_emitted += 1
        host_iso = datetime.now().isoformat()

        return CsiPacket(
            timestamp=host_iso,
            mac=sample.mac,
            channel=0,
            rssi=None,
            subcarriers=[],
            raw_iq=None,
            packet_id=sample.ts_ms,
            is_simulated=True,
            metadata={
                "source_mode": "replay",
                "hms_sample": sample.to_dict(),
                "host_received_at": host_iso,
                "replay_index": self._index,
                "replay_total": len(self._samples),
                "replay_speed": self.speed,
            },
        )

    def get_source_info(self) -> Dict[str, Any]:
        if self._completed and not self.loop:
            replay_state = "completed"
        elif self._connected:
            replay_state = "playing"
        else:
            replay_state = "stopped"

        try:
            display_path = str(self.resolved_path.relative_to(settings.WORKSPACE_DIR.resolve())).replace("\\", "/")
        except Exception:
            display_path = self.raw_file_path

        return {
            "type": "replay",
            "source_mode": "replay",
            "is_simulated": True,
            "connected": self._connected,
            "connection_state": "replay" if self._connected else "disconnected",
            "replay_file": display_path,
            "replay_speed": self.speed,
            "replay_loop": self.loop,
            "replay_state": replay_state,
            "replay_index": self._index,
            "replay_total": len(self._samples),
            "total_lines": self._total_lines,
            "ignored_lines": self._ignored_lines,
            "malformed_hms_lines": self._malformed_hms_lines,
            "packets_received": self._packets_emitted,
            "mac_address": self._device_mac,
            "peer": self._peer_name,
            "target": self._target_chip,
            "stream_period_ms": self._stream_period_ms,
            "last_error": self._last_error,
            "device_id": f"REPLAY-{self.resolved_path.name}",
            "firmware_version": "esp-radar/wifi_sensing_demo (HMS Replay)",
        }
