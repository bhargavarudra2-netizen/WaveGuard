import sqlite3
import json
from pathlib import Path
from typing import List, Optional, Dict, Any, Union
from ..core.config import settings
from ..models.schemas import EventRecord, EventType, DetectionRecord, OccupancyState, MotionState


class StorageService:
    def __init__(self, db_path: Optional[Union[Path, str]] = None):
        raw_path = db_path or settings.DATABASE_PATH
        if str(raw_path) == ":memory:":
            self.db_path: Union[Path, str] = ":memory:"
            # In SQLite, each connect(":memory:") is independent unless shared
            self._shared_memory_conn: Optional[sqlite3.Connection] = sqlite3.connect(":memory:", check_same_thread=False)
            self._shared_memory_conn.row_factory = sqlite3.Row
        else:
            self.db_path = Path(raw_path)
            self.db_path.parent.mkdir(parents=True, exist_ok=True)
            self._shared_memory_conn = None

        self.init_db()

    def _get_connection(self) -> sqlite3.Connection:
        if self._shared_memory_conn is not None:
            return self._shared_memory_conn

        conn = sqlite3.connect(str(self.db_path), check_same_thread=False)
        conn.row_factory = sqlite3.Row
        conn.execute("PRAGMA journal_mode=WAL;")
        return conn

    def init_db(self) -> None:
        with self._get_connection() as conn:
            conn.executescript("""
                CREATE TABLE IF NOT EXISTS events (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    event_type TEXT NOT NULL,
                    description TEXT NOT NULL,
                    timestamp TEXT NOT NULL,
                    metadata TEXT
                );

                CREATE TABLE IF NOT EXISTS detection_history (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    occupancy TEXT NOT NULL,
                    motion TEXT NOT NULL,
                    confidence REAL,
                    is_simulated INTEGER NOT NULL
                );

                CREATE INDEX IF NOT EXISTS idx_events_ts ON events(timestamp DESC);
                CREATE INDEX IF NOT EXISTS idx_detection_ts ON detection_history(timestamp DESC);
            """)

    def add_event(
        self,
        event_type: EventType,
        description: str,
        timestamp: str,
        metadata: Optional[Dict[str, Any]] = None
    ) -> EventRecord:
        meta_json = json.dumps(metadata) if metadata else None
        with self._get_connection() as conn:
            cursor = conn.execute(
                "INSERT INTO events (event_type, description, timestamp, metadata) VALUES (?, ?, ?, ?)",
                (event_type.value if hasattr(event_type, 'value') else str(event_type), description, timestamp, meta_json)
            )
            event_id = cursor.lastrowid
            conn.commit()

        return EventRecord(
            id=event_id,
            event_type=event_type,
            description=description,
            timestamp=timestamp,
            metadata=metadata
        )

    def get_events(self, limit: int = 50) -> List[EventRecord]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                "SELECT id, event_type, description, timestamp, metadata FROM events ORDER BY id DESC LIMIT ?",
                (limit,)
            )
            rows = cursor.fetchall()

        events = []
        for r in rows:
            meta = json.loads(r["metadata"]) if r["metadata"] else None
            events.append(
                EventRecord(
                    id=r["id"],
                    event_type=EventType(r["event_type"]),
                    description=r["description"],
                    timestamp=r["timestamp"],
                    metadata=meta
                )
            )
        return events

    def add_detection_record(
        self,
        timestamp: str,
        occupancy: OccupancyState,
        motion: MotionState,
        confidence: Optional[float],
        is_simulated: bool
    ) -> DetectionRecord:
        with self._get_connection() as conn:
            cursor = conn.execute(
                """INSERT INTO detection_history (timestamp, occupancy, motion, confidence, is_simulated)
                   VALUES (?, ?, ?, ?, ?)""",
                (
                    timestamp,
                    occupancy.value if hasattr(occupancy, 'value') else str(occupancy),
                    motion.value if hasattr(motion, 'value') else str(motion),
                    confidence,
                    1 if is_simulated else 0
                )
            )
            record_id = cursor.lastrowid
            conn.commit()

        return DetectionRecord(
            id=record_id,
            timestamp=timestamp,
            occupancy=occupancy,
            motion=motion,
            confidence=confidence,
            is_simulated=is_simulated
        )

    def get_detection_history(self, limit: int = 100) -> List[DetectionRecord]:
        with self._get_connection() as conn:
            cursor = conn.execute(
                """SELECT id, timestamp, occupancy, motion, confidence, is_simulated
                   FROM detection_history ORDER BY id DESC LIMIT ?""",
                (limit,)
            )
            rows = cursor.fetchall()

        records = []
        for r in rows:
            records.append(
                DetectionRecord(
                    id=r["id"],
                    timestamp=r["timestamp"],
                    occupancy=OccupancyState(r["occupancy"]),
                    motion=MotionState(r["motion"]),
                    confidence=r["confidence"],
                    is_simulated=bool(r["is_simulated"])
                )
            )
        return records

    def clear_all(self) -> None:
        with self._get_connection() as conn:
            conn.execute("DELETE FROM events")
            conn.execute("DELETE FROM detection_history")
            conn.commit()
