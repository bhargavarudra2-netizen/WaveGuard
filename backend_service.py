"""
backend_service.py — WAVEGUARD Observatory Backend Integration API
==================================================================
Part of the WAVEGUARD Project.

Provides standard REST and WebSocket endpoints for bridging raw or synthetic
CSI signals and ML predictions to frontend client dashboards.

Architecture:
- Data Source:
    * DEMO / SIMULATED mode: Uses CSIStreamSimulator + CSIFeatureExtractor + Classifiers
    * LIVE / HARDWARE mode: Reads from physical ESP32-S3 serial port (pyserial)
- Endpoints:
    * GET  /api/v1/detection         -> Current presence, movement, state, confidence
    * GET  /api/v1/csi/waveform      -> Latest subcarrier amplitude points for charts
    * GET  /api/v1/status            -> System & hardware connection flags
    * POST /api/v1/simulation/state  -> Manual state override (EMPTY, OCCUPIED_STATIONARY, OCCUPIED_MOVING)
"""

import http.server
import json
import os
import sys
import threading
import time
from typing import Dict, Any, List

sys.path.insert(0, os.path.abspath(os.path.dirname(__file__)))
from signal_processing.csi_stream_simulator import CSIStreamSimulator
from signal_processing.csi_parser import parse_csi_line, CSIPacket
from signal_processing.csi_feature_extractor import CSIFeatureExtractor
from ml.baseline_classifier import BaselineCSIClassifier
from ml.random_forest_pipeline import CSIRandomForestPipeline

PORT = 8000


class WaveguardStateEngine:
    """
    Manages live state, running background simulation or serial listening,
    extracting features, and updating predictions in thread-safe memory.
    """

    def __init__(self, mode: str = "demo"):
        self.mode = mode
        self.lock = threading.Lock()
        self.current_state = "EMPTY"  # "EMPTY", "OCCUPIED_STATIONARY", "OCCUPIED_MOVING"
        self.sim = CSIStreamSimulator(subcarrier_count=64, sample_rate_hz=20.0)
        self.feature_extractor = CSIFeatureExtractor(window_size=20)
        self.baseline_classifier = BaselineCSIClassifier()

        # Load RF pipeline if available
        self.rf_pipeline = CSIRandomForestPipeline()
        model_path = os.path.join(os.path.dirname(__file__), 'ml', 'csi_rf_model.joblib')
        if os.path.exists(model_path):
            try:
                self.rf_pipeline.load_model(model_path)
            except Exception:
                pass

        self.latest_packet: Optional[CSIPacket] = None
        self.latest_features: Dict[str, float] = {}
        self.latest_prediction: Dict[str, Any] = {
            "presence": False,
            "movement": False,
            "state": "EMPTY",
            "confidence": 0.85,
            "signal": 35.0,
            "mode": self.mode,
            "data_source": "SIMULATED",
            "disclaimer": "Simulated evaluation only. No physical hardware connected."
        }

        self._running = True
        self._thread = threading.Thread(target=self._loop, daemon=True)
        self._thread.start()

    def set_simulation_state(self, new_state: str) -> None:
        """Manually override current simulation state."""
        with self.lock:
            if new_state in ("EMPTY", "OCCUPIED_STATIONARY", "OCCUPIED_MOVING"):
                self.current_state = new_state

    def _loop(self) -> None:
        step = 0
        while self._running:
            step += 1
            t = step * 0.05
            with self.lock:
                state_to_sim = self.current_state

            line, meta = self.sim.generate_packet(state=state_to_sim, t_step=t)
            pkt = parse_csi_line(line, is_synthetic=True)

            if pkt:
                feats = self.feature_extractor.add_packet(pkt)
                with self.lock:
                    self.latest_packet = pkt
                    if feats:
                        self.latest_features = feats
                        pred = self.baseline_classifier.predict(feats)
                        self.latest_prediction = {
                            "presence": pred["presence"],
                            "movement": pred["movement"],
                            "state": pred["state"],
                            "confidence": pred["confidence"],
                            "signal": pred["signal"],
                            "mean_variance": pred["mean_variance"],
                            "mode": self.mode,
                            "data_source": "SIMULATED",
                            "timestamp": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                            "disclaimer": "Simulated evaluation only. No physical hardware connected."
                        }

            time.sleep(0.05)  # 20 Hz loop

    def get_detection(self) -> Dict[str, Any]:
        with self.lock:
            return dict(self.latest_prediction)

    def get_waveform(self) -> Dict[str, Any]:
        with self.lock:
            if self.latest_packet:
                return {
                    "timestamp": self.latest_packet.timestamp,
                    "subcarrier_count": self.latest_packet.subcarrier_count,
                    "amplitudes": [round(a, 2) for a in self.latest_packet.amplitudes],
                    "rssi": self.latest_packet.rssi,
                    "noise_floor": self.latest_packet.noise_floor,
                    "data_source": "SIMULATED"
                }
            return {
                "timestamp": int(time.time()),
                "subcarrier_count": 0,
                "amplitudes": [],
                "rssi": -55,
                "noise_floor": -95,
                "data_source": "SIMULATED"
            }

    def get_system_status(self) -> Dict[str, Any]:
        return {
            "appStatus": "ONLINE",
            "operatingMode": "DEMO",
            "esp32Connected": False,  # Always honest: physical hardware is not connected
            "backendConnected": True,
            "dataSource": "SIMULATED",
            "activeState": self.current_state
        }


# Global engine instance
ENGINE = WaveguardStateEngine(mode="demo")


class WaveguardHTTPHandler(http.server.BaseHTTPRequestHandler):
    """HTTP Request Handler implementing documented REST endpoints."""

    def _set_headers(self, status: int = 200, content_type: str = "application/json"):
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_OPTIONS(self):
        self._set_headers(204)

    def do_GET(self):
        path = self.path.split("?")[0]

        if path == "/api/v1/detection":
            self._set_headers(200)
            self.wfile.write(json.dumps(ENGINE.get_detection()).encode("utf-8"))

        elif path == "/api/v1/csi/waveform":
            self._set_headers(200)
            self.wfile.write(json.dumps(ENGINE.get_waveform()).encode("utf-8"))

        elif path == "/api/v1/status":
            self._set_headers(200)
            self.wfile.write(json.dumps(ENGINE.get_system_status()).encode("utf-8"))

        elif path == "/":
            self._set_headers(200, "text/html")
            html = "<h1>WAVEGUARD Observatory API Server</h1><p>Status: ONLINE (DEMO MODE)</p>"
            self.wfile.write(html.encode("utf-8"))

        else:
            self._set_headers(404)
            self.wfile.write(json.dumps({"error": "Endpoint not found"}).encode("utf-8"))

    def do_POST(self):
        path = self.path.split("?")[0]

        if path == "/api/v1/simulation/state":
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length).decode("utf-8")
            try:
                data = json.loads(body)
                requested_state = data.get("state")
                if requested_state in ("EMPTY", "OCCUPIED_STATIONARY", "OCCUPIED_MOVING"):
                    ENGINE.set_simulation_state(requested_state)
                    self._set_headers(200)
                    self.wfile.write(json.dumps({"success": True, "state": requested_state}).encode("utf-8"))
                else:
                    self._set_headers(400)
                    self.wfile.write(json.dumps({"error": "Invalid state"}).encode("utf-8"))
            except Exception as e:
                self._set_headers(400)
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))
        else:
            self._set_headers(404)
            self.wfile.write(json.dumps({"error": "Endpoint not found"}).encode("utf-8"))

    def log_message(self, format, *args):
        # Quiet down routine request logging
        pass


def run_server(port: int = PORT):
    server = http.server.ThreadingHTTPServer(("0.0.0.0", port), WaveguardHTTPHandler)
    print(f"[WAVEGUARD] Backend API Server listening on http://localhost:{port}")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("[WAVEGUARD] Backend Server stopping...")
        server.server_close()


if __name__ == "__main__":
    # If run with --test flag, test the engine quickly and exit
    if "--test" in sys.argv:
        print("[TEST] Verifying WaveguardStateEngine...")
        time.sleep(1.0)
        det = ENGINE.get_detection()
        wave = ENGINE.get_waveform()
        status = ENGINE.get_system_status()
        assert "presence" in det
        assert "amplitudes" in wave
        assert status["esp32Connected"] is False
        print(f"[OK] Detection: {det['state']}, Presence: {det['presence']}")
        print(f"[OK] Waveform: {wave['subcarrier_count']} subcarriers")
        print(f"[OK] Status: app={status['appStatus']}, hw={status['esp32Connected']}")
        print("[SUCCESS] Backend engine self-test passed.")
        sys.exit(0)

    run_server(PORT)
