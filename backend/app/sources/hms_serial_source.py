import asyncio
from collections import deque
from datetime import datetime
import threading
import time
from typing import Any, Callable, Deque, Dict, Optional, Tuple

from ..core.config import settings
from ..simulation.base import BaseCsiSource, CsiPacket
from .hms_parser import HmsControlMessage, HmsSample, parse_hms_line


def list_available_serial_ports() -> list[Dict[str, Optional[str]]]:
    """Safely enumerate available serial ports on the host without opening them."""
    try:
        import serial.tools.list_ports

        ports = []
        for p in serial.tools.list_ports.comports():
            ports.append({
                "device": p.device,
                "description": p.description,
                "hwid": p.hwid,
                "manufacturer": getattr(p, "manufacturer", None),
                "vid": f"0x{p.vid:04X}" if getattr(p, "vid", None) is not None else None,
                "pid": f"0x{p.pid:04X}" if getattr(p, "pid", None) is not None else None,
            })
        return ports
    except Exception:
        return []


class HmsSerialSource(BaseCsiSource):
    """
    Hardware telemetry source for ESP32-S3 wifi_sensing_demo firmware emitting `HMS:` JSON lines.

    Features:
    - Non-blocking background reader thread with clean cancellation on disconnect().
    - Safely ignores non-HMS ESP-IDF log lines, ANSI output, and malformed JSON.
    - Tracks monotonic packet arrival timestamps for stale-data watchdog integration.
    - Handles unexpected serial disconnections and controlled reconnection without crashing.
    """

    def __init__(
        self,
        port: Optional[str] = None,
        baudrate: Optional[int] = None,
        timeout: Optional[float] = None,
        serial_factory: Optional[Callable[..., Any]] = None,
        reconnect_interval_seconds: float = 2.0,
    ):
        cleaned_port = port.strip() if isinstance(port, str) else None
        self.port: Optional[str] = cleaned_port or settings.SERIAL_PORT
        self.baudrate: int = baudrate if baudrate is not None else settings.SERIAL_BAUDRATE
        self.timeout: float = timeout if timeout is not None else settings.SERIAL_TIMEOUT
        self._serial_factory = serial_factory
        self._reconnect_interval = max(0.5, float(reconnect_interval_seconds))

        self._serial: Any = None
        self._serial_lock = threading.Lock()
        self._queue_lock = threading.Lock()
        self._sample_queue: Deque[Tuple[HmsSample, str, float]] = deque(maxlen=512)

        self._stop_event = threading.Event()
        self._reader_thread: Optional[threading.Thread] = None
        self._should_run: bool = False

        self._connection_state: str = "disconnected"  # "disconnected" | "connecting" | "connected"
        self._last_error: Optional[str] = None
        self._last_reconnect_attempt_mono: float = 0.0

        self._packet_count: int = 0
        self._ignored_lines: int = 0
        self._malformed_hms_lines: int = 0
        self.last_packet_monotonic: Optional[float] = None
        self.last_packet_received_at: Optional[str] = None

        # Metadata discovered from HMS hello/config/sample frames
        self._device_mac: Optional[str] = None
        self._peer_name: Optional[str] = None
        self._target_chip: str = "esp32s3"
        self._stream_period_ms: Optional[int] = None
        self._disconnect_notified: bool = False

    def _create_serial(self) -> Any:
        if self._serial_factory is not None:
            return self._serial_factory(self.port, self.baudrate, timeout=self.timeout)
        import serial
        return serial.Serial(self.port, self.baudrate, timeout=self.timeout)

    def _open_serial(self) -> bool:
        if not self.port:
            self._connection_state = "disconnected"
            self._last_error = (
                "Serial port is not configured. Set WAVEGUARD_SERIAL_PORT or choose a COM port."
            )
            return False

        self._connection_state = "connecting"
        try:
            ser = self._create_serial()
            with self._serial_lock:
                self._serial = ser
            self._connection_state = "connected"
            self._last_error = None
            self._disconnect_notified = False
            self._start_reader_thread()
            return True
        except Exception as exc:
            with self._serial_lock:
                self._serial = None
            self._connection_state = "disconnected"
            self._last_error = f"Unable to open serial port {self.port}: {exc}"
            return False

    def _close_serial_handle(self) -> None:
        with self._serial_lock:
            ser = self._serial
            self._serial = None
        if ser is not None:
            try:
                if getattr(ser, "is_open", True):
                    ser.close()
            except Exception:
                pass

    def _start_reader_thread(self) -> None:
        if self._reader_thread is not None and self._reader_thread.is_alive():
            return
        self._stop_event.clear()
        self._reader_thread = threading.Thread(
            target=self._reader_loop,
            name=f"waveguard-hms-{self.port or 'serial'}",
            daemon=True,
        )
        self._reader_thread.start()

    def _reader_loop(self) -> None:
        while not self._stop_event.is_set() and self._should_run:
            with self._serial_lock:
                ser = self._serial

            if ser is None or not getattr(ser, "is_open", True):
                break

            try:
                raw_line = ser.readline()
            except Exception as exc:
                if not self._stop_event.is_set() and self._should_run:
                    self._last_error = f"Serial read error on {self.port}: {exc}"
                    self._connection_state = "disconnected"
                self._close_serial_handle()
                break

            if not raw_line:
                continue

            if isinstance(raw_line, bytes):
                line = raw_line.decode("utf-8", errors="replace")
            else:
                line = str(raw_line)

            self.ingest_raw_line(line)

    def ingest_raw_line(self, line: str) -> Optional[HmsSample]:
        """Process a single raw serial line. Useful for both reader thread and unit testing."""
        cleaned = line.lstrip("\ufeff").strip() if isinstance(line, str) else ""
        if not cleaned or not cleaned.startswith("HMS:"):
            if cleaned:
                self._ignored_lines += 1
            return None

        parsed = parse_hms_line(cleaned)
        if parsed is None:
            self._malformed_hms_lines += 1
            return None

        if isinstance(parsed, HmsControlMessage):
            if parsed.msg_type == "hello":
                target = parsed.payload.get("target")
                period = parsed.payload.get("stream_period_ms")
                if isinstance(target, str) and target:
                    self._target_chip = target
                if isinstance(period, int):
                    self._stream_period_ms = period
            elif parsed.msg_type == "config":
                mac = parsed.payload.get("mac")
                peer = parsed.payload.get("peer")
                if isinstance(mac, str) and mac:
                    self._device_mac = mac
                if isinstance(peer, str) and peer:
                    self._peer_name = peer
            return None

        # Valid HmsSample
        now_mono = time.monotonic()
        now_iso = datetime.now().isoformat()
        self.last_packet_monotonic = now_mono
        self.last_packet_received_at = now_iso
        self._device_mac = parsed.mac
        self._peer_name = parsed.peer
        self._packet_count += 1

        with self._queue_lock:
            self._sample_queue.append((parsed, now_iso, now_mono))

        return parsed

    async def connect(self) -> bool:
        self._should_run = True
        self._stop_event.clear()
        self._last_reconnect_attempt_mono = time.monotonic()
        return await asyncio.to_thread(self._open_serial)

    async def disconnect(self) -> None:
        self._should_run = False
        self._stop_event.set()
        self._close_serial_handle()

        thread = self._reader_thread
        if thread is not None and thread.is_alive():
            await asyncio.to_thread(thread.join, 2.0)
        self._reader_thread = None

        self._connection_state = "disconnected"
        with self._queue_lock:
            self._sample_queue.clear()

    def is_connected(self) -> bool:
        with self._serial_lock:
            ser = self._serial
        return (
            self._connection_state == "connected"
            and ser is not None
            and bool(getattr(ser, "is_open", True))
        )

    def get_connection_state(self) -> str:
        if self.is_connected():
            return "connected"
        return self._connection_state

    def pop_disconnect_notification(self) -> Optional[str]:
        """Return an error reason once if serial unexpectedly disconnected since last check."""
        if (
            self._should_run
            and not self.is_connected()
            and self._last_error
            and not self._disconnect_notified
        ):
            self._disconnect_notified = True
            return self._last_error
        return None

    async def get_next_packet(self) -> Optional[CsiPacket]:
        if not self._should_run:
            return None

        # Attempt controlled reconnection if disconnected while active
        if not self.is_connected() and self.port:
            now_mono = time.monotonic()
            if now_mono - self._last_reconnect_attempt_mono >= self._reconnect_interval:
                self._last_reconnect_attempt_mono = now_mono
                await asyncio.to_thread(self._open_serial)

        item: Optional[Tuple[HmsSample, str, float]] = None
        with self._queue_lock:
            if self._sample_queue:
                item = self._sample_queue.popleft()

        if item is None:
            await asyncio.sleep(0.05)
            return None

        sample, host_iso, host_mono = item
        return CsiPacket(
            timestamp=host_iso,
            mac=sample.mac,
            channel=0,
            rssi=None,
            subcarriers=[],
            raw_iq=None,
            packet_id=sample.ts_ms,
            is_simulated=False,
            metadata={
                "source_mode": "hardware",
                "hms_sample": sample.to_dict(),
                "host_received_at": host_iso,
                "host_received_monotonic": host_mono,
            },
        )

    def get_source_info(self) -> Dict[str, Any]:
        return {
            "type": "hardware",
            "source_mode": "hardware",
            "is_simulated": False,
            "connected": self.is_connected(),
            "connection_state": self.get_connection_state(),
            "port": self.port,
            "baudrate": self.baudrate,
            "timeout": self.timeout,
            "mac_address": self._device_mac,
            "peer": self._peer_name,
            "target": self._target_chip,
            "stream_period_ms": self._stream_period_ms,
            "packets_received": self._packet_count,
            "ignored_lines": self._ignored_lines,
            "malformed_hms_lines": self._malformed_hms_lines,
            "last_error": self._last_error,
            "device_id": f"ESP32S3-{self.port or 'UNCONFIGURED'}",
            "firmware_version": "esp-radar/wifi_sensing_demo (HMS)",
        }
