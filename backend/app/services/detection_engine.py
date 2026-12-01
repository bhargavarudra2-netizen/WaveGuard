from datetime import datetime
from typing import Optional, Dict, Any
from collections import deque

from ..models.schemas import (
    OccupancyState,
    MotionState,
    MotionLabel,
    PresenceState,
    DetectionCurrent,
    CsiFeatures,
)
from ..simulation.base import CsiPacket
from ..sources.hms_parser import HmsSample


class DetectionEngine:
    """
    Detection engine for WAVEGUARD supporting:
    1. Heuristic CSI subcarrier variance evaluation (simulated / raw CSI mode).
    2. ESP32-S3 HMS telemetry evaluation (hardware / replay mode) with strict
       separation of motion detection from uncalibrated presence detection.
    """

    def __init__(
        self,
        motion_threshold_variance: float = 6.0,
        occupancy_threshold_variance: float = 1.8,
        history_window: int = 10,
    ):
        self.motion_threshold = motion_threshold_variance
        self.occupancy_threshold = occupancy_threshold_variance
        self.history_window = history_window

        # Rolling states for smoothing (raw CSI path)
        self._variance_history: deque = deque(maxlen=history_window)
        self._consecutive_motion_hits = 0
        self._consecutive_idle_hits = 0

        # Current state
        self.current_occupancy: OccupancyState = OccupancyState.UNCERTAIN
        self.current_motion: MotionState = MotionState.INACTIVE
        self.current_motion_label: MotionLabel = MotionLabel.INACTIVE
        self.current_presence_state: PresenceState = PresenceState.UNKNOWN
        self.current_confidence: Optional[float] = 0.5
        self.last_update: str = datetime.now().isoformat()
        self.is_simulated: bool = True
        self.data_source: str = "simulated"

    def reset(self) -> None:
        self._variance_history.clear()
        self._consecutive_motion_hits = 0
        self._consecutive_idle_hits = 0
        self.current_occupancy = OccupancyState.UNCERTAIN
        self.current_motion = MotionState.INACTIVE
        self.current_motion_label = MotionLabel.INACTIVE
        self.current_presence_state = PresenceState.UNKNOWN
        self.current_confidence = 0.5

    def mark_stale(
        self,
        timestamp: Optional[str] = None,
        details: Optional[Dict[str, Any]] = None,
        is_hms: bool = False,
        data_source: Optional[str] = None,
        is_simulated: Optional[bool] = None,
    ) -> DetectionCurrent:
        """
        Transition detection state when watchdog detects stream silence.
        Confidence is explicitly set to None (no fresh score manufactured).
        For HMS streams, motion transitions to UNKNOWN and presence to UNKNOWN.
        """
        self.last_update = timestamp or datetime.now().isoformat()
        self.current_occupancy = OccupancyState.UNCERTAIN
        self.current_presence_state = PresenceState.UNKNOWN
        self.current_motion = MotionState.UNKNOWN if is_hms else MotionState.INACTIVE
        self.current_motion_label = MotionLabel.UNKNOWN
        self.current_confidence = None

        src = data_source if data_source is not None else self.data_source
        sim = is_simulated if is_simulated is not None else self.is_simulated

        stale_details: Dict[str, Any] = {
            "reason": "stale_data_timeout",
            "motion_threshold": self.motion_threshold,
            "occupancy_threshold": self.occupancy_threshold,
        }
        if details:
            stale_details.update(details)

        return DetectionCurrent(
            occupancy=self.current_occupancy,
            motion=self.current_motion,
            motion_state=self.current_motion_label,
            presence_state=self.current_presence_state,
            confidence=None,
            timestamp=self.last_update,
            is_simulated=sim,
            data_source=src,
            details=stale_details,
        )

    def evaluate_hms(
        self,
        sample: HmsSample,
        data_source: str = "hardware",
        is_simulated: bool = False,
        timestamp: Optional[str] = None,
    ) -> DetectionCurrent:
        """
        Evaluate a validated ESP32-S3 HMS telemetry frame.

        Strict semantics:
        - Motion reflects firmware `motion_status` (ACTIVE vs INACTIVE).
        - Presence MUST remain UNKNOWN whenever `train_thresholds_valid` is False
          or `presence_ready` is False.
        - Never promotes `motion_status=True` into `PRESENT` / `OCCUPIED`.
        - Confidence remains None unless a calibrated statistical/ML model exists.
        """
        self.is_simulated = is_simulated
        self.data_source = data_source
        self.last_update = timestamp or datetime.now().isoformat()

        if sample.motion_status:
            self.current_motion = MotionState.ACTIVE
            self.current_motion_label = MotionLabel.ACTIVE
        else:
            self.current_motion = MotionState.INACTIVE
            self.current_motion_label = MotionLabel.INACTIVE

        if not sample.train_thresholds_valid or not sample.presence_ready:
            self.current_presence_state = PresenceState.UNKNOWN
            self.current_occupancy = OccupancyState.UNCERTAIN
            if not sample.train_thresholds_valid:
                presence_reason = "presence_training_thresholds_invalid"
            else:
                presence_reason = "presence_not_ready"
        elif sample.presence_someone_status:
            self.current_presence_state = PresenceState.PRESENT
            self.current_occupancy = OccupancyState.OCCUPIED
            presence_reason = "firmware_presence_detected"
        else:
            self.current_presence_state = PresenceState.ABSENT
            self.current_occupancy = OccupancyState.EMPTY
            presence_reason = "firmware_presence_absent"

        self.current_confidence = None

        return DetectionCurrent(
            occupancy=self.current_occupancy,
            motion=self.current_motion,
            motion_state=self.current_motion_label,
            presence_state=self.current_presence_state,
            confidence=None,
            timestamp=self.last_update,
            is_simulated=self.is_simulated,
            data_source=self.data_source,
            details={
                "reason": presence_reason,
                "firmware_state_name": sample.state_name,
                "init_stage_name": sample.init_stage_name,
                "jitter_value": sample.jitter_value,
                "wander_value": sample.wander_value,
                "smooth_scaled": sample.smooth_scaled,
                "enter_level_scaled": sample.enter_level_scaled,
                "exit_level_scaled": sample.exit_level_scaled,
                "train_thresholds_valid": sample.train_thresholds_valid,
                "train_status_name": sample.train_status_name,
                "train_sample_count": sample.train_sample_count,
                "presence_ready": sample.presence_ready,
                "ts_ms": sample.ts_ms,
                "mac": sample.mac,
                "peer": sample.peer,
            },
        )

    def evaluate(self, packet: CsiPacket, features: CsiFeatures) -> DetectionCurrent:
        """
        Evaluate new CSI packet and extracted features to update occupancy & motion states.
        """
        self.is_simulated = packet.is_simulated
        self.data_source = str(packet.metadata.get("source_mode", "simulated" if packet.is_simulated else "hardware"))
        self.last_update = datetime.now().isoformat()
        variance = features.variance
        self._variance_history.append(variance)

        # Require minimal sample buffer to avoid false initial triggers
        if len(self._variance_history) < 3:
            self.current_occupancy = OccupancyState.UNCERTAIN
            self.current_motion = MotionState.INACTIVE
            self.current_motion_label = MotionLabel.INACTIVE
            self.current_presence_state = PresenceState.UNKNOWN
            return DetectionCurrent(
                occupancy=OccupancyState.UNCERTAIN,
                motion=MotionState.INACTIVE,
                motion_state=MotionLabel.INACTIVE,
                presence_state=PresenceState.UNKNOWN,
                confidence=0.5,
                timestamp=self.last_update,
                is_simulated=self.is_simulated,
                data_source=self.data_source,
                details={"reason": "calibrating_window", "samples": len(self._variance_history)},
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

        self.current_motion_label = (
            MotionLabel.ACTIVE if self.current_motion == MotionState.ACTIVE else MotionLabel.INACTIVE
        )

        # 2. Occupancy Detection
        if self.current_motion == MotionState.ACTIVE:
            self.current_occupancy = OccupancyState.OCCUPIED
            self.current_presence_state = PresenceState.PRESENT
            self.current_confidence = min(0.98, 0.70 + (smoothed_var / 25.0) * 0.25)
            reason = "active_human_movement"
        elif smoothed_var >= self.occupancy_threshold:
            self.current_occupancy = OccupancyState.OCCUPIED
            self.current_presence_state = PresenceState.PRESENT
            self.current_confidence = min(0.88, 0.65 + (smoothed_var / 10.0) * 0.2)
            reason = "stationary_presence_detected"
        elif smoothed_var < (self.occupancy_threshold * 0.75):
            self.current_occupancy = OccupancyState.EMPTY
            self.current_presence_state = PresenceState.ABSENT
            self.current_confidence = 0.92
            reason = "channel_quiescent_empty_room"
        else:
            self.current_occupancy = OccupancyState.UNCERTAIN
            self.current_presence_state = PresenceState.UNKNOWN
            self.current_confidence = 0.55
            reason = "variance_near_boundary"

        return DetectionCurrent(
            occupancy=self.current_occupancy,
            motion=self.current_motion,
            motion_state=self.current_motion_label,
            presence_state=self.current_presence_state,
            confidence=round(self.current_confidence, 2),
            timestamp=self.last_update,
            is_simulated=self.is_simulated,
            data_source=self.data_source,
            details={
                "reason": reason,
                "smoothed_variance": round(smoothed_var, 3),
                "motion_threshold": self.motion_threshold,
                "occupancy_threshold": self.occupancy_threshold,
            },
        )
