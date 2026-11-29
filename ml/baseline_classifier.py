"""
baseline_classifier.py — Rule-Based Heuristic CSI Presence Classifier
=====================================================================
Part of the WAVEGUARD Project.

Classifies extracted CSI feature vectors into one of three states:
1. EMPTY:                 presence=False, movement=False
2. OCCUPIED_STATIONARY:   presence=True,  movement=False
3. OCCUPIED_MOVING:       presence=True,  movement=True

Uses domain-specific adaptive thresholding on:
- mean_variance:          Global variance across subcarriers
- max_subcarrier_var:     Variance of the single most responsive subcarrier
- dsr:                    Dynamic-to-Static ratio

Does NOT assume movement detection proves human presence detection.
Outputs a prediction dictionary matching the backend API and frontend schema.
"""

from typing import Dict, Any, Tuple


class BaselineCSIClassifier:
    """
    Heuristic rule-based threshold classifier for Wi-Fi CSI human presence.
    """

    def __init__(
        self,
        motion_var_threshold: float = 4.0,
        presence_var_threshold: float = 0.22,
        presence_max_var_threshold: float = 0.35,
    ):
        self.motion_var_threshold = motion_var_threshold
        self.presence_var_threshold = presence_var_threshold
        self.presence_max_var_threshold = presence_max_var_threshold

    def predict(self, features: Dict[str, float]) -> Dict[str, Any]:
        """
        Classify feature dictionary and return detection state and simulated confidence.
        """
        mean_var = features.get('mean_variance', 0.0)
        max_var = features.get('max_subcarrier_var', 0.0)
        dsr = features.get('dsr', 0.0)
        mean_amp = features.get('mean_amplitude', 30.0)

        # 1. Check for Active Movement
        if mean_var >= self.motion_var_threshold or max_var >= (self.motion_var_threshold * 2.5):
            state = "OCCUPIED_MOVING"
            presence = True
            movement = True
            # Compute confidence normalized by threshold distance
            conf = min(0.98, 0.75 + (mean_var / (self.motion_var_threshold * 4.0)) * 0.23)

        # 2. Check for Stationary Presence (subtle micro-movements, breathing)
        elif (mean_var >= self.presence_var_threshold and max_var >= self.presence_max_var_threshold) or dsr >= 0.00095:
            state = "OCCUPIED_STATIONARY"
            presence = True
            movement = False
            # Confidence based on subcarrier sensitivity
            conf = min(0.92, 0.70 + ((max_var - self.presence_max_var_threshold) / 0.5) * 0.20)
            conf = max(0.60, conf)

        # 3. Channel is undisturbed -> Empty room
        else:
            state = "EMPTY"
            presence = False
            movement = False
            # High confidence when variance is well below threshold
            conf = min(0.96, 0.82 + max(0.0, (self.presence_var_threshold - mean_var) / self.presence_var_threshold) * 0.14)

        return {
            "state": state,
            "presence": presence,
            "movement": movement,
            "confidence": round(float(conf), 3),
            "signal": round(float(mean_amp), 1),
            "mean_variance": round(mean_var, 4),
            "max_variance": round(max_var, 4),
            "disclaimer": "Threshold-based baseline inference. Evaluated on simulated/synthetic pipeline."
        }


if __name__ == '__main__':
    print("[TEST] Running BaselineCSIClassifier self-test...")
    classifier = BaselineCSIClassifier()

    empty_feats = {'mean_variance': 0.15, 'max_subcarrier_var': 0.25, 'dsr': 0.0006, 'mean_amplitude': 32.0}
    stat_feats = {'mean_variance': 0.24, 'max_subcarrier_var': 0.42, 'dsr': 0.0011, 'mean_amplitude': 32.0}
    mov_feats = {'mean_variance': 12.5, 'max_subcarrier_var': 45.0, 'dsr': 0.05, 'mean_amplitude': 30.0}

    pred_empty = classifier.predict(empty_feats)
    pred_stat = classifier.predict(stat_feats)
    pred_mov = classifier.predict(mov_feats)

    assert pred_empty['state'] == 'EMPTY'
    assert pred_empty['presence'] is False and pred_empty['movement'] is False

    assert pred_stat['state'] == 'OCCUPIED_STATIONARY'
    assert pred_stat['presence'] is True and pred_stat['movement'] is False

    assert pred_mov['state'] == 'OCCUPIED_MOVING'
    assert pred_mov['presence'] is True and pred_mov['movement'] is True

    print(f"[OK] Empty prediction:      {pred_empty['state']} (conf={pred_empty['confidence']})")
    print(f"[OK] Stationary prediction: {pred_stat['state']} (conf={pred_stat['confidence']})")
    print(f"[OK] Moving prediction:     {pred_mov['state']} (conf={pred_mov['confidence']})")
    print("[SUCCESS] BaselineCSIClassifier unit test passed cleanly.")
