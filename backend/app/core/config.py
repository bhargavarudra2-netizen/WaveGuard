from pathlib import Path
from typing import List


class Settings:
    PROJECT_NAME: str = "WAVEGUARD Backend"
    VERSION: str = "0.1.0"
    API_V1_PREFIX: str = "/api/v1"

    # Host & Port
    HOST: str = "0.0.0.0"
    PORT: int = 8000

    # CORS configuration for React frontend development
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:5173",
        "http://127.0.0.1:5173",
        "http://localhost:8080",
        "*"
    ]

    # Database
    BASE_DIR: Path = Path(__file__).resolve().parents[2]
    DATABASE_PATH: Path = BASE_DIR / "waveguard.db"

    # Engine settings
    DEFAULT_DATA_SOURCE: str = "simulated"  # "simulated" | "hardware"
    STREAM_INTERVAL_SECONDS: float = 0.2     # 5 Hz update rate for processing loop
    HISTORY_MAX_RECORDS: int = 200
    CSI_STALE_TIMEOUT_SECONDS: float = 3.0   # Watchdog threshold for packet silence


settings = Settings()
