# WAVEGUARD OBSERVATORY

> **WiFi CSI (Channel State Information) Human Presence and Movement Detection System**  
> B.Tech Minor Project — Scientific Network Monitoring & Human Sensing

---

## 1. Project Overview

**WAVEGUARD** is an intelligent wireless sensing platform that leverages 802.11 Wi-Fi Channel State Information (CSI) to detect human presence, stationary occupancy (respiration/micro-movement), and active motion without cameras or wearable devices.

By monitoring subcarrier perturbations in the physical layer caused by human body multipath reflections, WAVEGUARD provides non-intrusive, privacy-preserving room occupancy detection.

---

## 2. System Architecture

```
WAVEGUARD
├── frontend/                     # Modern React + TypeScript + Vite + Recharts Observatory UI
│   ├── src/components/           # OccupancyCard, SignalMonitor, DetectionPanel, etc.
│   └── src/data/simulation.ts    # Dashboard simulation engine
│
├── backend_service.py            # Lightweight Python REST API & state engine
│
├── firmware/                     # ESP-IDF firmware for upcoming ESP32-S3 deployment
│   ├── csi_recv/                 # Promiscuous CSI receiver firmware
│   ├── csi_send/                 # 802.11n packet transmitter
│   ├── csi_recv_router/          # Single-device receiver using AP router pings
│   └── wifi_sensing_demo/        # On-device sensing demo with FSM & status LEDs
│
├── signal_processing/            # CSI signal processing pipeline
│   ├── csi_parser.py             # Official 25-column Espressif CSI CSV parser
│   ├── csi_stream_simulator.py   # Virtual ESP32-S3 serial stream simulator
│   ├── csi_feature_extractor.py  # 8-dim windowed feature extractor (variance, DSR, correlation)
│   ├── csi_data_read_parse.py    # Espressif PyQt5 serial analyzer
│   └── csi_viewer.html           # Standalone browser CSI visualizer
│
├── ml/                           # Presence & Movement Classification
│   ├── data_schema.md            # Complete data specification & contract
│   ├── baseline_classifier.py    # Domain-specific threshold classifier
│   ├── random_forest_pipeline.py # 3-class Random Forest ML pipeline (EMPTY, STATIONARY, MOVING)
│   └── csi_rf_model.joblib       # Serialized model weights
│
├── data/                         # Strictly partitioned datasets
│   ├── simulated/                # Synthetic test benchmarks (marked SYNTHETIC_ONLY)
│   ├── real/                     # Reserved strictly for physical ESP32-S3 recordings
│   └── sample_csi_format.csv     # Official Espressif CSV format reference
│
├── docs/                         # Theoretical documentation & licensing
│   ├── ATTRIBUTION.md            # Espressif Systems attribution & copyright notices
│   ├── LICENSE-esp-csi.txt       # Apache License 2.0
│   └── *.md                      # Theory: OFDM, Wireless Channels, Location, Applications
│
└── tests/                        # Comprehensive automated test suite
    └── test_csi_pipeline.py      # End-to-end verification of all pipeline stages
```

---

## 3. Detection States

WAVEGUARD separates room status into three mutually exclusive states:
1. **`EMPTY`**: Room is unoccupied. Subcarrier fluctuations are bounded by ambient thermal noise.
2. **`OCCUPIED_STATIONARY`**: Human is present but stationary (sitting, resting). Micro-movements from thoracic expansion during respiration induce subtle periodic oscillations (~0.2–0.35 Hz) on sensitive subcarriers.
3. **`OCCUPIED_MOVING`**: Human is moving (walking, gesturing). High-magnitude Doppler shifts and multi-subcarrier variance.

*Key Rule*: Movement detection does NOT automatically prove human presence. The pipeline independently estimates both presence and movement.

---

## 4. Software Preparation (No-Hardware Testing)

Since physical ESP32-S3 hardware is currently in transit, the complete signal processing and ML stack is fully developed and testable in software:

### Run the Pipeline Test Suite:
```bash
python -m unittest tests/test_csi_pipeline.py
```

### Run the Backend Integration API:
```bash
python backend_service.py
```
* Endpoints:
  * `GET http://localhost:8000/api/v1/detection`
  * `GET http://localhost:8000/api/v1/csi/waveform`
  * `GET http://localhost:8000/api/v1/status`

### Run the Frontend Dashboard:
```bash
cd frontend
npm run dev
```
Open **`http://localhost:5174/`** in your browser.

---

## 5. Third-Party Licensing

Firmware components and theoretical documentation are derived from the official **Espressif Systems `esp-csi`** repository ([https://github.com/espressif/esp-csi](https://github.com/espressif/esp-csi)), licensed under the **Apache License 2.0**.
See [docs/ATTRIBUTION.md](./docs/ATTRIBUTION.md) and [docs/LICENSE-esp-csi.txt](./docs/LICENSE-esp-csi.txt) for complete notices.
