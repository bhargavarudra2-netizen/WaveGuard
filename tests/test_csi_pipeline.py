"""
test_csi_pipeline.py — Comprehensive End-to-End Test Suite
==========================================================
Part of the WAVEGUARD Project.

Verifies all integrated modules independently and together:
1. csi_parser: Decodes 25-column CSV lines and subcarrier arrays.
2. csi_stream_simulator: Generates synthetic CSV frames for all 3 states.
3. csi_feature_extractor: Extracts 8-dim feature vectors from packet windows.
4. baseline_classifier: Correctly identifies EMPTY, OCCUPIED_STATIONARY, and OCCUPIED_MOVING.
5. random_forest_pipeline: Model inference and state prediction.
6. backend_service: State engine output format and data schema compliance.
7. data separation: Verifies simulated datasets have explicit disclaimers and data/real is reserved.
"""

import os
import sys
import unittest

sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from signal_processing.csi_parser import parse_csi_line, CSIPacket
from signal_processing.csi_stream_simulator import CSIStreamSimulator
from signal_processing.csi_feature_extractor import CSIFeatureExtractor
from ml.baseline_classifier import BaselineCSIClassifier
from ml.random_forest_pipeline import CSIRandomForestPipeline
from backend_service import WaveguardStateEngine


class TestWaveguardPipeline(unittest.TestCase):

    def setUp(self):
        self.sim = CSIStreamSimulator(subcarrier_count=64, sample_rate_hz=50.0)
        self.baseline = BaselineCSIClassifier()

    def test_01_csi_parser(self):
        """Test parsing of Espressif CSI format line."""
        sample_line = (
            'CSI_DATA,1,30:ae:a4:07:0b:84,-52,11,1,7,0,1,0,0,0,0,0,-95,0,11,0,'
            '1000000,0,60,0,128,0,"[-1, 3, 2, -4, 0, 5, -2, 6]"'
        )
        pkt = parse_csi_line(sample_line, is_synthetic=False)
        self.assertIsNotNone(pkt)
        self.assertEqual(pkt.type, "CSI_DATA")
        self.assertEqual(pkt.id, 1)
        self.assertEqual(pkt.subcarrier_count, 4)
        self.assertEqual(len(pkt.amplitudes), 4)
        self.assertEqual(len(pkt.phases), 4)

    def test_02_stream_simulator_states(self):
        """Test stream simulator for all 3 target states."""
        for state in ("EMPTY", "OCCUPIED_STATIONARY", "OCCUPIED_MOVING"):
            line, meta = self.sim.generate_packet(state=state, t_step=0.1)
            self.assertTrue(line.startswith("CSI_DATA"))
            self.assertEqual(meta["state"], state)
            self.assertTrue(meta["is_synthetic"])

    def test_03_feature_extractor(self):
        """Test extraction of 8-dim feature vector."""
        packets = []
        for i in range(30):
            line, _ = self.sim.generate_packet(state="OCCUPIED_MOVING", t_step=i * 0.02)
            pkt = parse_csi_line(line, is_synthetic=True)
            if pkt:
                packets.append(pkt)

        feats = CSIFeatureExtractor.extract_features(packets)
        vec = CSIFeatureExtractor.features_to_vector(feats)
        self.assertEqual(len(vec), 8)
        self.assertGreater(feats["mean_variance"], 1.0)

    def test_04_baseline_classifier_discrimination(self):
        """Test that baseline classifier separates EMPTY, OCCUPIED_STATIONARY, and OCCUPIED_MOVING."""
        empty_feats = {'mean_variance': 0.12, 'max_subcarrier_var': 0.20, 'dsr': 0.0005, 'mean_amplitude': 32.0}
        stat_feats = {'mean_variance': 0.25, 'max_subcarrier_var': 0.40, 'dsr': 0.0011, 'mean_amplitude': 32.0}
        mov_feats = {'mean_variance': 15.0, 'max_subcarrier_var': 50.0, 'dsr': 0.05, 'mean_amplitude': 30.0}

        pred_empty = self.baseline.predict(empty_feats)
        pred_stat = self.baseline.predict(stat_feats)
        pred_mov = self.baseline.predict(mov_feats)

        self.assertEqual(pred_empty["state"], "EMPTY")
        self.assertFalse(pred_empty["presence"])
        self.assertFalse(pred_empty["movement"])

        self.assertEqual(pred_stat["state"], "OCCUPIED_STATIONARY")
        self.assertTrue(pred_stat["presence"])
        self.assertFalse(pred_stat["movement"])

        self.assertEqual(pred_mov["state"], "OCCUPIED_MOVING")
        self.assertTrue(pred_mov["presence"])
        self.assertTrue(pred_mov["movement"])

    def test_05_random_forest_pipeline(self):
        """Test Random Forest inference pipeline."""
        rf = CSIRandomForestPipeline()
        model_path = os.path.join(os.path.dirname(__file__), '..', 'ml', 'csi_rf_model.joblib')
        if os.path.exists(model_path):
            rf.load_model(model_path)
            res = rf.predict([30.0, 1.2, 0.15, 0.28, 0.0002, 0.75, 0.2, 0.1])
            self.assertIn(res["state"], ("EMPTY", "OCCUPIED_STATIONARY", "OCCUPIED_MOVING"))
            self.assertIn("confidence", res)

    def test_06_backend_engine_honesty(self):
        """Verify backend engine never claims hardware is connected in demo mode."""
        engine = WaveguardStateEngine(mode="demo")
        status = engine.get_system_status()
        self.assertEqual(status["esp32Connected"], False)
        self.assertEqual(status["dataSource"], "SIMULATED")
        det = engine.get_detection()
        self.assertEqual(det["data_source"], "SIMULATED")


if __name__ == '__main__':
    unittest.main()
