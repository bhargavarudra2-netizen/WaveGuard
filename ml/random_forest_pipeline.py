"""
random_forest_pipeline.py — Scikit-Learn Random Forest CSI Classifier
====================================================================
Part of the WAVEGUARD Project.

DISCLAIMER:
This pipeline is constructed and validated using synthetic data to prepare
the software stack and training workflow ahead of physical ESP32-S3 delivery.
DO NOT claim physical accuracy or hardware benchmark metrics based on synthetic data.
Retraining on physical hardware data (saved to data/real/) is required upon arrival.

Features Used (8 dimensions):
['mean_amplitude', 'std_amplitude', 'mean_variance', 'max_subcarrier_var',
 'dsr', 'subcarrier_correlation', 'hf_energy_ratio', 'rssi_variance']

Target Classes:
- 0: EMPTY
- 1: OCCUPIED_STATIONARY
- 2: OCCUPIED_MOVING
"""

import os
import sys
from typing import Dict, List, Tuple, Any, Optional

try:
    import numpy as np
    from sklearn.ensemble import RandomForestClassifier
    from sklearn.metrics import classification_report, confusion_matrix
    from sklearn.model_selection import train_test_split
    import joblib
    HAS_SKLEARN = True
except ImportError:
    HAS_SKLEARN = False

# Safe imports for both direct and module execution
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))
from signal_processing.csi_feature_extractor import CSIFeatureExtractor, FEATURE_NAMES
from signal_processing.csi_parser import parse_csi_file
from signal_processing.csi_stream_simulator import CSIStreamSimulator

CLASS_LABELS = ["EMPTY", "OCCUPIED_STATIONARY", "OCCUPIED_MOVING"]
LABEL_TO_ID = {label: i for i, label in enumerate(CLASS_LABELS)}
ID_TO_LABEL = {i: label for i, label in enumerate(CLASS_LABELS)}


class CSIRandomForestPipeline:
    """
    End-to-end Machine Learning Pipeline for CSI Presence Classification.
    """

    def __init__(self, n_estimators: int = 50, max_depth: int = 8, random_state: int = 42):
        self.n_estimators = n_estimators
        self.max_depth = max_depth
        self.random_state = random_state
        self.model: Optional[Any] = None

        if HAS_SKLEARN:
            self.model = RandomForestClassifier(
                n_estimators=n_estimators,
                max_depth=max_depth,
                random_state=random_state,
                class_weight='balanced'
            )

    def extract_windows_from_packets(
        self,
        packets: list,
        label: str,
        window_size: int = 30,
        step: int = 10
    ) -> Tuple[List[List[float]], List[int]]:
        """
        Slice a packet list into overlapping windows and extract feature vectors.
        """
        X = []
        y = []
        target_id = LABEL_TO_ID[label]

        for start in range(0, len(packets) - window_size + 1, step):
            win = packets[start:start + window_size]
            feats = CSIFeatureExtractor.extract_features(win)
            vec = CSIFeatureExtractor.features_to_vector(feats)
            X.append(vec)
            y.append(target_id)

        return X, y

    def train_on_synthetic_data(self, samples_per_class: int = 200, window_size: int = 30) -> Dict[str, Any]:
        """
        Generate synthetic streams for all three classes, extract windows, and train the model.
        """
        if not HAS_SKLEARN:
            raise RuntimeError("scikit-learn is required for CSIRandomForestPipeline")

        sim = CSIStreamSimulator(sample_rate_hz=50.0)
        X_all: List[List[float]] = []
        y_all: List[int] = []

        from signal_processing.csi_parser import parse_csi_line

        for state in CLASS_LABELS:
            packets = []
            for i in range(samples_per_class + window_size):
                line, _ = sim.generate_packet(state=state, t_step=i * 0.02)
                pkt = parse_csi_line(line, is_synthetic=True)
                if pkt:
                    packets.append(pkt)

            X_state, y_state = self.extract_windows_from_packets(packets, state, window_size=window_size, step=5)
            X_all.extend(X_state)
            y_all.extend(y_state)

        X_arr = np.array(X_all, dtype=np.float64)
        y_arr = np.array(y_all, dtype=np.int64)

        X_train, X_test, y_train, y_test = train_test_split(
            X_arr, y_arr, test_size=0.25, random_state=self.random_state, stratify=y_arr
        )

        self.model.fit(X_train, y_train)
        train_acc = float(self.model.score(X_train, y_train))
        test_acc = float(self.model.score(X_test, y_test))

        return {
            "train_samples": len(X_train),
            "test_samples": len(X_test),
            "synthetic_train_accuracy": round(train_acc, 4),
            "synthetic_test_accuracy": round(test_acc, 4),
            "feature_importances": {
                name: round(float(imp), 4)
                for name, imp in zip(FEATURE_NAMES, self.model.feature_importances_)
            },
            "disclaimer": "Trained exclusively on synthetic data for pipeline verification. Does not represent hardware validation."
        }

    def predict(self, feature_vector: List[float]) -> Dict[str, Any]:
        """
        Predict state and probability distribution from an 8-dim feature vector.
        """
        if self.model is None:
            raise RuntimeError("Model has not been trained or loaded yet.")

        vec = np.array([feature_vector], dtype=np.float64)
        pred_id = int(self.model.predict(vec)[0])
        probabilities = self.model.predict_proba(vec)[0]

        state = ID_TO_LABEL[pred_id]
        confidence = float(probabilities[pred_id])

        presence = state in ("OCCUPIED_STATIONARY", "OCCUPIED_MOVING")
        movement = state == "OCCUPIED_MOVING"

        return {
            "state": state,
            "presence": presence,
            "movement": movement,
            "confidence": round(confidence, 3),
            "probabilities": {
                label: round(float(prob), 3)
                for label, prob in zip(CLASS_LABELS, probabilities)
            },
            "disclaimer": "Model inference running on synthetic-trained weights."
        }

    def save_model(self, filepath: str) -> None:
        """Serialize trained model to disk."""
        if self.model is not None and HAS_SKLEARN:
            joblib.dump(self.model, filepath)

    def load_model(self, filepath: str) -> None:
        """Load trained model from disk."""
        if HAS_SKLEARN and os.path.exists(filepath):
            self.model = joblib.load(filepath)


if __name__ == '__main__':
    print("[TEST] Running CSIRandomForestPipeline self-test...")
    pipeline = CSIRandomForestPipeline(n_estimators=30, max_depth=6)

    metrics = pipeline.train_on_synthetic_data(samples_per_class=150, window_size=30)
    print(f"[OK] Training complete. Synthetic Test Accuracy: {metrics['synthetic_test_accuracy']}")
    print(f"[OK] Feature Importances: {metrics['feature_importances']}")

    # Test prediction on synthetic sample
    dummy_vec = [30.0, 1.2, 0.15, 0.28, 0.0002, 0.75, 0.2, 0.1]
    res = pipeline.predict(dummy_vec)
    print(f"[OK] Prediction on test vector: {res['state']} (conf={res['confidence']})")
    assert res['state'] in CLASS_LABELS

    # Test model saving
    save_path = os.path.join(os.path.dirname(__file__), 'csi_rf_model.joblib')
    pipeline.save_model(save_path)
    assert os.path.exists(save_path)
    print(f"[OK] Model successfully serialized to {save_path}")

    print("[SUCCESS] CSIRandomForestPipeline unit test passed cleanly.")
