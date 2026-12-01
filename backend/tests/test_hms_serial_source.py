import asyncio
import json
import threading
import time

from backend.app.sources.hms_serial_source import HmsSerialSource
from backend.tests.test_hms_parser import make_valid_sample_dict


class FakeSerialPort:
    def __init__(self, lines=None, fail_after_reads=None):
        self.is_open = True
        self._lines = list(lines or [])
        self._fail_after_reads = fail_after_reads
        self._reads = 0

    def readline(self):
        if not self.is_open:
            raise OSError("Port closed")
        self._reads += 1
        if self._fail_after_reads is not None and self._reads > self._fail_after_reads:
            raise OSError("Simulated USB unplug")
        if self._lines:
            item = self._lines.pop(0)
            return item.encode("utf-8") if isinstance(item, str) else item
        time.sleep(0.02)
        return b""

    def close(self):
        self.is_open = False


def test_serial_source_unconfigured_port_does_not_crash():
    async def _run():
        src = HmsSerialSource(port=None)
        connected = await src.connect()
        assert connected is False
        assert src.is_connected() is False
        info = src.get_source_info()
        assert info["connection_state"] == "disconnected"
        assert info["last_error"] is not None
        await src.disconnect()

    asyncio.run(_run())


def test_serial_source_unavailable_port():
    def failing_factory(port, baudrate, timeout=1.0):
        raise OSError(f"could not open port '{port}': FileNotFoundError")

    async def _run():
        src = HmsSerialSource(port="COM99", baudrate=921600, serial_factory=failing_factory)
        connected = await src.connect()
        assert connected is False
        assert src.is_connected() is False
        assert "COM99" in (src.get_source_info()["last_error"] or "")
        await src.disconnect()

    asyncio.run(_run())


def test_serial_source_connection_streaming_and_shutdown():
    sample_active = make_valid_sample_dict(ts_ms=1000, motion_status=True, motion_state=1)
    sample_idle = make_valid_sample_dict(ts_ms=1050, motion_status=False, motion_state=0, state_name="IDLE")
    fake_lines = [
        "I (10) boot: ESP32-S3 starting\n",
        'HMS:{"type":"hello","transport":"stdio","target":"esp32s3","stream_period_ms":50}\n',
        "HMS:{broken json line\n",
        f"HMS:{json.dumps(sample_active)}\n",
        f"HMS:{json.dumps(sample_idle)}\n",
    ]
    created_ports = []

    def factory(port, baudrate, timeout=1.0):
        p = FakeSerialPort(fake_lines)
        created_ports.append(p)
        return p

    async def _run():
        src = HmsSerialSource(port="COM99", baudrate=921600, serial_factory=factory)
        assert await src.connect() is True
        assert src.is_connected() is True

        packets = []
        deadline = time.monotonic() + 2.0
        while len(packets) < 2 and time.monotonic() < deadline:
            pkt = await src.get_next_packet()
            if pkt:
                packets.append(pkt)
            else:
                await asyncio.sleep(0.02)

        assert len(packets) == 2
        assert packets[0].is_simulated is False
        assert packets[0].metadata["source_mode"] == "hardware"
        assert packets[0].metadata["hms_sample"]["motion_status"] is True
        assert packets[1].metadata["hms_sample"]["motion_status"] is False

        info = src.get_source_info()
        assert info["ignored_lines"] >= 1
        assert info["malformed_hms_lines"] == 1
        assert info["mac_address"] == "aa:d2:06:6d:a1:40"

        await src.disconnect()
        assert src.is_connected() is False
        assert created_ports[0].is_open is False

    asyncio.run(_run())


def test_serial_source_disconnect_and_recovery():
    attempt = {"count": 0}
    sample_1 = make_valid_sample_dict(ts_ms=100, motion_status=True)
    sample_2 = make_valid_sample_dict(ts_ms=200, motion_status=False)

    def factory(port, baudrate, timeout=1.0):
        attempt["count"] += 1
        if attempt["count"] == 1:
            # Succeeds for first line, then triggers USB disconnect error
            return FakeSerialPort([f"HMS:{json.dumps(sample_1)}\n"], fail_after_reads=2)
        # Subsequent reconnect succeeds cleanly
        return FakeSerialPort([f"HMS:{json.dumps(sample_2)}\n"])

    async def _run():
        src = HmsSerialSource(
            port="COM99",
            baudrate=921600,
            serial_factory=factory,
            reconnect_interval_seconds=0.5,
        )
        assert await src.connect() is True

        # Consume first packet
        pkt1 = None
        for _ in range(30):
            pkt1 = await src.get_next_packet()
            if pkt1:
                break
            await asyncio.sleep(0.02)
        assert pkt1 is not None
        assert pkt1.metadata["hms_sample"]["ts_ms"] == 100

        # Wait briefly for reader thread to experience simulated unplug
        await asyncio.sleep(0.15)
        assert src.is_connected() is False
        err_msg = src.pop_disconnect_notification()
        assert err_msg is not None

        # Wait for controlled reconnect interval and consume second packet
        pkt2 = None
        deadline = time.monotonic() + 2.5
        while pkt2 is None and time.monotonic() < deadline:
            pkt2 = await src.get_next_packet()
            await asyncio.sleep(0.03)

        assert pkt2 is not None
        assert pkt2.metadata["hms_sample"]["ts_ms"] == 200
        assert src.is_connected() is True
        await src.disconnect()

    asyncio.run(_run())
