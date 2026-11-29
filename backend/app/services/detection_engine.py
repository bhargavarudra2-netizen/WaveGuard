from datetime import datetime
from typing import Optional, Dict, Any, List
from collections import deque

from ..models.schemas import OccupancyState, MotionState, DetectionCurrent, CsiFeatures
from ..simulation.base import CsiPacket


class DetectionEngine:
    """
    Heuristic rule-based detection engine for CSI-based sensing.
    Explicitly separates motion detection from occupancy detection:
    - Motion is determined by high-frequency variance bursts.
    - Occupancy is determined by deviation from empty room baseline and persistent subtle variance (e.g. stationary human breathing).
    """

    def __init__(
        self,
        motion_threshold_variance: float = 6.0,
        occupancy_threshold_variance: float = 1.8,
        history_window: int = 10
    ):
        self.motion_threshold = motion_threshold_variance
        self.occupancy_threshold = occupancy_threshold_variance
        self.history_window = history_window

        # Rolling states for smoothing
        self._variance_history: deque = deque(maxlen=history_window)
        self._consecutive_motion_hits = 0
        self._consecutive_idle_hits = 0

        # Current state
        self.current_occupancy: OccupancyState = OccupancyState.UNCERTAIN
        self.current_motion: MotionState = MotionState.INACTIVE
        self.current_confidence: float = 0.5
        self.last_update: str = datetime.now().isoformat()
        self.is_simulated: bool = True

    def reset(self) -> None:
        self._variance_history.clear()
        self._consecutive_motion_hits = 0
        self._consecutive_idle_hits = 0
        self.current_occupancy = OccupancyState.UNCERTAIN
        self.current_motion = MotionState.INACTIVE
        self.current_confidence = 0.5

    def mark_stale(
        self,
        timestamp: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None
    ) -> DetectionCurrent:
        """
        Transition detection state to uncertain / inactive when watchdog detects stream silence.
        Confidence is explicitly set to None (no fresh score manufactured).
        """
        self.last_update = timestamp or datetime.now().isoformat()
        self.current_occupancy = OccupancyState.UNCERTAIN
        self.current_motion = MotionState.INACTIVE
        self.current_confidence = None

        stale_details = {
            "reason": "stale_data_timeout",
            "motion_threshold": self.motion_threshold,
            "occupancy_threshold": self.occupancy_threshold
        }
        if details:
            stale_details.update(details)

        return DetectionCurrent(
            occupancy=self.current_occupancy,
            motion=self.current_motion,
            confidence=None,
            timestamp=self.last_update,
            is_simulated=self.is_simulated,
            details=stale_details
        )

    def evaluate(self, packet: CsiPacket, features: CsiFeatures) -> DetectionCurrent:
        """
        Evaluate new CSI packet and extracted features to update occupancy & motion states.
        """
        self.is_simulated = packet.is_simulated
        self.last_update = datetime.now().isoformat()
        variance = features.variance
        self._variance_history.append(variance)

        # Require minimal sample buffer to avoid false initial triggers
        if len(self._variance_history) < 3:
            return DetectionCurrent(
                occupancy=OccupancyState.UNCERTAIN,
                motion=MotionState.INACTIVE,
                confidence=0.5,
                timestamp=self.last_update,
                is_simulated=self.is_simulated,
                details={"reason": "calibrating_window", "samples": len(self._variance_history)}
            )

        smoothed_var = sum(self._variance_history) / len(self._variance_history)

        # 1. Motion Detection
        if smoothed_var >= self.motion_threshold:
            self._consecutive_motion_hits += 1
            self._consecutive_idle_hits = 0
            if self._consecutive_motion_hits >= 2:
                self.current_motion = MotionState.ACTIVE
        else:
            self._consecutive_idle_hits += 1
            if self._consecutive_idle_hits >= 3:
                self.current_motion = MotionState.INACTIVE
                self._consecutive_motion_hits = 0

        # 2. Occupancy Detection
        # If motion is active, room is definitely occupied
        if self.current_motion == MotionState.ACTIVE:
            self.current_occupancy = OccupancyState.OCCUPIED
            self.current_confidence = min(0.98, 0.70 + (smoothed_var / 25.0) * 0.25)
            reason = "active_human_movement"
        # If no active motion, check for stationary occupant
        elif smoothed_var >= self.occupancy_threshold:
            self.current_occupancy = OccupancyState.OCCUPIED
            self.current_confidence = min(0.88, 0.65 + (smoothed_var / 10.0) * 0.2)
            reason = "stationary_presence_detected"
        elif smoothed_var < (self.occupancy_threshold * 0.75):
            self.current_occupancy = OccupancyState.EMPTY
            self.current_confidence = 0.92
            reason = "channel_quiescent_empty_room"
        else:
            # Hysteresis band
            self.current_occupancy = OccupancyState.UNCERTAIN
            self.current_confidence = 0.55
            reason = "variance_near_boundary"

        return DetectionCurrent(
            occupancy=self.current_occupancy,
            motion=self.current_motion,
            confidence=round(self.current_confidence, 2),
            timestamp=self.last_update,
            is_simulated=self.is_simulated,
            details={
                "reason": reason,
                "smoothed_variance": round(smoothed_var, 3),
                "motion_threshold": self.motion_threshold,
                "occupancy_threshold": self.occupancy_threshold
            }
        )
