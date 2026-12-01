import os
from pathlib import Path
from typing import List, Optional


def _parse_int_env(name: str, default: int) -> int:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return int(raw.strip())
    except ValueError:
        return default


def _parse_float_env(name: str, default: float) -> float:
    raw = os.getenv(name)
    if raw is None or not raw.strip():
        return default
    try:
        return float(raw.strip())
    except ValueError:
        return default


class Settings:
    PROJECT_NAME: str = "WAVEGUARD Backend"
    VERSION: str = "0.1.0"
    API_V1_PREFIX: str = "/api/v1"

    # Host & Port
    HOST: str = os.getenv("WAVEGUARD_HOST", "0.0.0.0")
    PORT: int = _parse_int_env("WAVEGUARD_PORT", 8000)

    # CORS configuration for React frontend development
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8080",
        "*"
    ]

    # Paths
    BASE_DIR: Path = Path(__file__).resolve().parents[2]
    WORKSPACE_DIR: Path = BASE_DIR.parent
    DATABASE_PATH: Path = BASE_DIR / "waveguard.db"

    # Engine settings
    DEFAULT_DATA_SOURCE: str = os.getenv("WAVEGUARD_DATA_SOURCE", "simulated").strip().lower() or "simulated"
    STREAM_INTERVAL_SECONDS: float = 0.2     # 5 Hz update rate for simulator loop
    HISTORY_MAX_RECORDS: int = 200
    CSI_STALE_TIMEOUT_SECONDS: float = _parse_float_env("WAVEGUARD_STALE_TIMEOUT", 3.0)

    # ESP32-S3 Serial Configuration (Firmware sdkconfig uses 921600 baud)
    SERIAL_PORT: Optional[str] = os.getenv("WAVEGUARD_SERIAL_PORT", "").strip() or None
    SERIAL_BAUDRATE: int = _parse_int_env("WAVEGUARD_SERIAL_BAUDRATE", 921600)
    SERIAL_TIMEOUT: float = _parse_float_env("WAVEGUARD_SERIAL_TIMEOUT", 1.0)

    # HMS Replay Configuration
    REPLAY_FILE: Optional[str] = os.getenv("WAVEGUARD_REPLAY_FILE", "").strip() or None
    REPLAY_SPEED: float = _parse_float_env("WAVEGUARD_REPLAY_SPEED", 1.0)


settings = Settings()
