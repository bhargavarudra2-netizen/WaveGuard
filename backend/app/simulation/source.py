import math
import random
import time
from datetime import datetime
from typing import Optional, List, Dict, Any

from .base import BaseCsiSource, CsiPacket


class CsiSimulatorSource(BaseCsiSource):
    """
    Deterministic & configurable synthetic CSI data source.
    Simulates multipath subcarrier amplitude fluctuations across 64 subcarriers.
    """

    def __init__(
        self,
        subcarriers_count: int = 64,
        seed: Optional[int] = 42,
        mode: str = "cycle",  # "empty", "stationary", "movement", or "cycle"
        cycle_period_seconds: float = 12.0
    ):
        self.subcarriers_count = subcarriers_count
        self.mode = mode
        self.cycle_period_seconds = cycle_period_seconds
        self.rng = random.Random(seed)
        self._connected = False
        self._packet_count = 0
        self._start_time = 0.0

        # Baseline channel frequency response across subcarriers
        self._baseline = [
            50.0 + 4.0 * math.sin(i * 0.15) for i in range(self.subcarriers_count)
        ]

    async def connect(self) -> bool:
        self._connected = True
        self._start_time = time.time()
        return True

    async def disconnect(self) -> None:
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected

    def set_mode(self, mode: str) -> None:
        """Switch simulation mode manually ('empty', 'stationary', 'movement', 'cycle')."""
        self.mode = mode

    def _get_current_effective_mode(self) -> str:
        if self.mode != "cycle":
            return self.mode

        # In cycle mode, rotate through 3 states:
        # 0.0 to 0.33 of cycle: empty
        # 0.33 to 0.66 of cycle: stationary presence
        # 0.66 to 1.0 of cycle: active movement
        elapsed = time.time() - self._start_time
        phase = (elapsed % self.cycle_period_seconds) / self.cycle_period_seconds
        if phase < 0.33:
            return "empty"
        elif phase < 0.66:
            return "stationary"
        else:
            return "movement"

    async def get_next_packet(self) -> Optional[CsiPacket]:
        if not self._connected:
            return None

        self._packet_count += 1
        effective_mode = self._get_current_effective_mode()
        amplitudes: List[float] = []

        rssi_base = -45
        if effective_mode == "empty":
            # Empty room: minimal variance (thermal noise ~1.0)
            noise_sigma = 1.0
            rssi = rssi_base + self.rng.randint(-1, 1)
            for i in range(self.subcarriers_count):
                val = self._baseline[i] + self.rng.gauss(0, noise_sigma)
                amplitudes.append(round(abs(val), 3))

        elif effective_mode == "stationary":
            # Stationary person: static multi-path shift (-3 to -6 dB attenuation on some subcarriers)
            # but low temporal variance (subtle chest/breathing movement ~2.0)
            noise_sigma = 1.8
            rssi = rssi_base - 3 + self.rng.randint(-1, 1)
            for i in range(self.subcarriers_count):
                shift = -3.5 * math.cos(i * 0.2)
                val = self._baseline[i] + shift + self.rng.gauss(0, noise_sigma)
                amplitudes.append(round(abs(val), 3))

        else:  # "movement"
            # Active movement: strong dynamic scattering, Doppler-induced fluctuations (variance ~10.0)
            noise_sigma = 9.5
            rssi = rssi_base - 6 + self.rng.randint(-4, 4)
            t = time.time()
            for i in range(self.subcarriers_count):
                doppler = 6.0 * math.sin(2.0 * math.pi * 1.5 * t + i * 0.25)
                val = self._baseline[i] + doppler + self.rng.gauss(0, noise_sigma)
                amplitudes.append(round(abs(val), 3))

        return CsiPacket(
            timestamp=datetime.now().isoformat(),
            mac="1A:2B:3C:4D:5E:6F",
            channel=6,
            rssi=rssi,
            subcarriers=amplitudes,
            raw_iq=None,
            packet_id=self._packet_count,
            is_simulated=True,
            metadata={
                "simulation_mode": effective_mode,
                "configured_mode": self.mode
            }
        )

    def get_source_info(self) -> Dict[str, Any]:
        return {
            "type": "simulated",
            "is_simulated": True,
            "connected": self._connected,
            "subcarriers_count": self.subcarriers_count,
            "mode": self.mode,
            "packets_generated": self._packet_count,
            "device_id": "VIRTUAL-ESP32S3-01",
            "firmware_version": "esp-csi-simulated-v1.0"
        }


class HardwareSerialSource(BaseCsiSource):
    """
    Hardware CSI source interface for real ESP32-S3 devices connected via UART.
    Integrates parser from data_pipeline when hardware is connected.
    """

    def __init__(self, port: str = "COM5", baud: int = 921600):
        self.port = port
        self.baud = baud
        self._connected = False
        self._serial = None
        self._packet_count = 0

    async def connect(self) -> bool:
        try:
            import serial
            self._serial = serial.Serial(self.port, self.baud, timeout=0.1)
            self._connected = True
            return True
        except Exception:
            self._connected = False
            return False

    async def disconnect(self) -> None:
        if self._serial and self._serial.is_open:
            self._serial.close()
        self._connected = False

    def is_connected(self) -> bool:
        return self._connected and (self._serial is not None and self._serial.is_open)

    async def get_next_packet(self) -> Optional[CsiPacket]:
        if not self.is_connected() or not self._serial:
            return None

        try:
            line = self._serial.readline().decode("utf-8", errors="replace").strip()
            if not line or "CSI_DATA" not in line:
                return None

            # Parse line using data_pipeline csi_parser logic
            from data_pipeline.csi_parser import parse_csi_line
            parsed = parse_csi_line(line)
            if not parsed:
                return None

            self._packet_count += 1
            return CsiPacket(
                timestamp=datetime.now().isoformat(),
                mac=parsed["mac"],
                channel=parsed["channel"],
                rssi=parsed["rssi"],
                subcarriers=parsed["amplitude"],
                raw_iq=parsed["raw_iq"],
                packet_id=parsed["packet_id"],
                is_simulated=False,
                metadata={"first_word_invalid": parsed["first_word_invalid"]}
            )
        except Exception:
            return None

    def get_source_info(self) -> Dict[str, Any]:
        return {
            "type": "hardware",
            "is_simulated": False,
            "connected": self.is_connected(),
            "port": self.port,
            "baud": self.baud,
            "packets_received": self._packet_count,
            "device_id": "ESP32S3-PHYSICAL",
            "firmware_version": "esp-csi-v1.x"
        }
