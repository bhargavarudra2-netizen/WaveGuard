from datetime import datetime
from typing import Optional, Callable, List, Dict, Any

from ..models.schemas import EventType, EventRecord, OccupancyState, MotionState
from .storage import StorageService


class EventService:
    def __init__(self, storage: StorageService):
        self.storage = storage
        self._prev_occupancy: Optional[OccupancyState] = None
        self._prev_motion: Optional[MotionState] = None
        self._listeners: List[Callable[[EventRecord], Any]] = []

    def add_listener(self, callback: Callable[[EventRecord], Any]) -> None:
        self._listeners.append(callback)

    def _notify(self, event: EventRecord) -> None:
        for listener in self._listeners:
            try:
                listener(event)
            except Exception:
                pass

    def reset_transition_tracking(self) -> None:
        self._prev_occupancy = None
        self._prev_motion = None

    def record_event(
        self,
        event_type: EventType,
        description: str,
        timestamp: Optional[str] = None,
        metadata: Optional[Dict[str, Any]] = None
    ) -> EventRecord:
        ts = timestamp or datetime.now().isoformat()
        event = self.storage.add_event(event_type, description, ts, metadata)
        self._notify(event)
        return event

    def check_state_transitions(
        self,
        new_occupancy: OccupancyState,
        new_motion: MotionState,
        timestamp: Optional[str] = None
    ) -> List[EventRecord]:
        events_generated: List[EventRecord] = []
        ts = timestamp or datetime.now().isoformat()

        # Motion transition (ignore transitions into UNKNOWN since stale/disconnect records those)
        if self._prev_motion is not None and new_motion != self._prev_motion:
            if new_motion == MotionState.ACTIVE:
                evt = self.record_event(
                    EventType.MOTION_STARTED,
                    "Motion activity detected in monitored zone.",
                    ts,
                    {"motion": new_motion.value, "previous": self._prev_motion.value}
                )
                events_generated.append(evt)
            elif new_motion == MotionState.INACTIVE and self._prev_motion == MotionState.ACTIVE:
                evt = self.record_event(
                    EventType.MOTION_STOPPED,
                    "Motion ceased. Monitored zone has returned to quiet state.",
                    ts,
                    {"motion": new_motion.value, "previous": self._prev_motion.value}
                )
                events_generated.append(evt)

        # Occupancy transition
        if self._prev_occupancy is not None and new_occupancy != self._prev_occupancy:
            if new_occupancy in (OccupancyState.OCCUPIED, OccupancyState.EMPTY):
                evt = self.record_event(
                    EventType.OCCUPANCY_CHANGED,
                    f"Room occupancy transitioned from {self._prev_occupancy.value} to {new_occupancy.value}.",
                    ts,
                    {"previous": self._prev_occupancy.value, "current": new_occupancy.value}
                )
                events_generated.append(evt)

        self._prev_occupancy = new_occupancy
        self._prev_motion = new_motion
        return events_generated

    def record_device_connected(self, device_name: str, data_source: str) -> EventRecord:
        return self.record_event(
            EventType.DEVICE_CONNECTED,
            f"Device '{device_name}' connected successfully via {data_source}.",
            metadata={"device": device_name, "data_source": data_source}
        )

    def record_device_disconnected(self, device_name: str, reason: str = "Stopped") -> EventRecord:
        return self.record_event(
            EventType.DEVICE_DISCONNECTED,
            f"Device '{device_name}' disconnected: {reason}.",
            metadata={"device": device_name, "reason": reason}
        )

    def record_data_stream_stale(self, seconds_elapsed: float) -> EventRecord:
        return self.record_event(
            EventType.DATA_STREAM_STALE,
            f"Telemetry stream timed out after {seconds_elapsed:.1f}s of silence.",
            metadata={"timeout_seconds": seconds_elapsed}
        )

    def record_data_stream_recovered(self) -> EventRecord:
        return self.record_event(
            EventType.DATA_STREAM_RECOVERED,
            "Telemetry stream resumed. New packets arriving.",
            metadata={}
        )

    def record_replay_started(self, replay_file: str, speed: float, total_samples: int) -> EventRecord:
        return self.record_event(
            EventType.REPLAY_STARTED,
            f"HMS replay started from '{replay_file}' ({total_samples} samples @ {speed}x speed).",
            metadata={"replay_file": replay_file, "speed": speed, "total_samples": total_samples}
        )

    def record_replay_stopped(self, replay_file: str, reason: str = "Stopped") -> EventRecord:
        return self.record_event(
            EventType.REPLAY_STOPPED,
            f"HMS replay stopped ({reason}): '{replay_file}'.",
            metadata={"replay_file": replay_file, "reason": reason}
        )
