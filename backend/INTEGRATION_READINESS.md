# WAVEGUARD — Integration Readiness Audit Report
Date: 2026-11-29  
Status: Passed — Ready for Frontend Integration  

---

## 1. Audit Results

### Backend Endpoints Verification
All documented REST endpoints and the WebSocket stream were audited and verified to exist and return compliant response schemas:

| Method | Endpoint | Status | Response Model | Verification Notes |
|---|---|---|---|---|
| `GET` | `/` | Confirmed | Dict | Root discovery, returns API links |
| `GET` | `/api/v1/system/status` | Confirmed | `SystemStatus` | Accurately tracks uptime, data source, and engine state |
| `POST` | `/api/v1/system/start` | Confirmed | `SystemControlResponse` | Starts ingestion loop; idempotent via `asyncio.Lock` |
| `POST` | `/api/v1/system/stop` | Confirmed | `SystemControlResponse` | Safely stops loop; cancels background tasks cleanly |
| `POST` | `/api/v1/system/simulation/scenario` | **Audited & Upgraded** | `SimulationScenarioResponse` | Validates mode query parameter via `SimulationMode` enum; returns 422 on invalid inputs |
| `GET` | `/api/v1/detection/current` | Confirmed | `DetectionCurrent` | Decouples occupancy from motion; marks `is_simulated: true` |
| `GET` | `/api/v1/detection/history` | Confirmed | `DetectionHistoryResponse` | Parameterized limit query; indexed retrieval |
| `GET` | `/api/v1/signal/latest` | Confirmed | `SignalInfo` | Tracks RSSI, packet rate, subcarrier count, and DSR |
| `GET` | `/api/v1/events` | Confirmed | `EventsResponse` | Audit log of state transitions |
| `GET` | `/api/v1/model/metrics` | Confirmed | `ModelMetrics` | Strictly returns `null` metrics with `evaluation_data_available: false` |
| `GET` | `/api/v1/device/info` | Confirmed | `DeviceInfo` | Returns virtual/hardware device parameters |
| `WS` | `/ws/live` | Confirmed | `WebSocketMessage` envelope | Standardized envelope across `initial_state`, `live_update`, `event`, and `pong` |

### Concurrency and Idempotency
- **Start/Stop Atomicity**: Added an internal `asyncio.Lock` to `DataManager`. Rapid parallel calls to `/start` or `/stop` do not spawn duplicate loops, produce race conditions, or leak memory.
- **SQLite Persistence Across Restarts**: Verified that `waveguard.db` in WAL mode persists records across server restarts. `StorageService` was updated to support both filepath-based instances and shared in-memory instances cleanly.

---

## 2. Bugs Found and Fixed During Audit

1. **Simulation Scenario Endpoint Schema & Validation**:
   - *Issue*: `POST /api/v1/system/simulation/scenario` returned untyped dicts and allowed arbitrary strings to be submitted with 200 responses.
   - *Fix*: Created the `SimulationMode` enum (`empty`, `stationary`, `movement`, `cycle`) and `SimulationScenarioResponse` model in `schemas.py`. Invalid inputs now receive HTTP 422 Unprocessable Entity with descriptive error messages.
2. **WebSocket Pong Envelope Inconsistency**:
   - *Issue*: When receiving `"ping"`, the endpoint returned `{"type": "pong", "timestamp": "..."}` without a `"data"` object, violating envelope consistency.
   - *Fix*: Updated `websocket.py` to return `{"type": "pong", "timestamp": "...", "data": {}}`.
3. **StorageService String/Path Type Discrepancy**:
   - *Issue*: Initializing `StorageService(":memory:")` raised an `AttributeError: 'str' object has no attribute 'parent'`.
   - *Fix*: Updated `storage.py` to accept `Union[Path, str]` and preserve shared memory connections for test isolation.
4. **Data Manager Start/Stop Concurrency Protection**:
   - *Issue*: Concurrent rapid calls to `start()` had a potential window where multiple background tasks could be created.
   - *Fix*: Wrapped state transitions in an `asyncio.Lock()`.
5. **Stale-Data Watchdog Implementation**:
   - *Issue*: When incoming packets ceased, detection engine retained previous state (e.g. reporting `occupied`), risking false positive occupancy reports indefinitely.
   - *Fix*: Implemented monotonic packet arrival tracking with `CSI_STALE_TIMEOUT_SECONDS = 3.0`. When stream silence exceeds 3.0s, the stream transitions to `data_stale: true`, `device_connection_status: "stale"`, `occupancy: "uncertain"`, `motion: "inactive"`, and `confidence: null`, emitting a single `data_stream_stale` event and broadcasting immediate WebSocket notifications. Upon packet resumption, the engine resets buffers and emits `data_stream_recovered`.

---

## 3. Test Suite Execution Results

All 27 automated tests across 5 test suites pass in ~1.1 seconds:

```
============================= test session starts =============================
platform win32 -- Python 3.13.7, pytest-9.2.0, pluggy-1.7.0
rootdir: D:\rudra\WAVEGUARD
plugins: anyio-4.16.0
collected 27 items

backend\tests\test_api_endpoints.py ..........                           [ 37%]
backend\tests\test_audit_persistence.py ..                               [ 44%]
backend\tests\test_detection_scenarios.py .......                        [ 70%]
backend\tests\test_detection_services.py ....                            [ 85%]
backend\tests\test_watchdog.py ...                                       [ 96%]
backend\tests\test_websocket.py .                                        [100%]

======================== 27 passed, 1 warning in 1.10s ========================
```

======================== 24 passed, 1 warning in 1.21s ========================
```

---

## 4. Detection Engine Evaluation & Empirical Limitations

The heuristic engine was evaluated across 7 scenario profiles. The findings and limitations are documented below:

### Empirical Findings
1. **Empty Room**:
   - Quiescent signal temporal variance $< 1.35$ keeps state solidly at `occupancy: "empty"` and `motion: "inactive"` with high confidence (0.92).
2. **Stationary Presence**:
   - Subtle chest/breathing displacement variance ($\approx 2.0 - 3.5$) successfully registers `occupancy: "occupied"` while keeping `motion: "inactive"`.
   - *Latency*: It requires approximately 10 packets (~2.0 seconds at 5 Hz) of continuous presence to fill the rolling history window before flipping from `uncertain` to `occupied`.
3. **Human Movement**:
   - Rapid displacement ($\text{variance} > 8.0$) triggers `motion: "active"` within 2 consecutive packets (~400 ms) with confidence up to 0.98.
4. **Transition Lag (Occupied $\to$ Empty)**:
   - Due to the compound rolling windows (10-sample window in `CsiSignalProcessor` for calculating temporal variance + 10-sample window in `DetectionEngine` for smoothing variance), there is a **~3.2 to 3.4 second clearing delay** (16–17 packets at 5 Hz) after a person exits before the state returns to `empty` and `inactive`.
5. **Noisy Signal & Interference**:
   - An isolated 1-packet noise spike (e.g. electrical glitch or 2.4 GHz interference burst) does **not** trigger false motion because the engine enforces `_consecutive_motion_hits >= 2`. However, it momentarily elevates the rolling variance into the `uncertain` hysteresis band.
6. **Signal Interruption / Packet Loss & Watchdog Resolution**:
   - The autonomous stale-data watchdog now monitors the stream using monotonic packet arrival time.
   - If silence exceeds `3.0` seconds:
     - Marks `data_stale: true` and `device_connection_status: "stale"`.
     - Flips occupancy to `uncertain`, motion to `inactive`, and nulls confidence.
     - Emits a single `data_stream_stale` event.
     - Pushes an immediate WebSocket live update to clients without waiting for a new packet.
   - When new packets arrive, the engine flushes historical variance buffers to avoid stale contaminated states and emits `data_stream_recovered`.

---

## 5. Hardware Integration Readiness & Format Differences

A critical audit was conducted comparing the existing Python ingestion pipeline and the compiled ESP-IDF firmware (`esp-csi/examples/esp-radar/wifi_sensing_demo`):

### Critical Architecture Discrepancies
1. **Firmware Output Format Mismatch**:
   - `data_pipeline/csi_collector.py` and `csi_parser.py` expect raw 25-field CSV strings beginning with `"CSI_DATA"`, which is emitted only by the basic `get-started/csi_recv` example.
   - The compiled `wifi_sensing_demo` firmware does **not** print `CSI_DATA` CSV lines. Instead, it runs on-device sensing (`esp_wifi_sensing`) and outputs either ESP-LOG messages (`WAVEGUARD: MOTION ACTIVE | AP=...`) or structured line-oriented JSON prefixed with `HMS:` via its `web_serial_monitor.c` module.
2. **Processing Location Ambiguity**:
   - *Option A (Host-side DSP)*: Flash firmware that dumps raw `CSI_DATA` CSV (e.g. `csi_recv_router`). The backend performs all FFT, subcarrier filtering, and detection.
   - *Option B (On-chip Sensing)*: Use the compiled `wifi_sensing_demo` firmware. The backend acts as a telemetry bridge, ingesting the `HMS:` JSON stream (`jitter_value`, `wander_value`, `presence_someone_status`).
3. **Subcarrier I/Q Interpretation**:
   - In `csi_parser.py`, subcarrier amplitudes are calculated as $A = \sqrt{I^2 + Q^2}$ from alternating byte pairs.
   - **Caveat**: On ESP32-S3, CSI byte ordering, sign extension (8-bit signed vs 12-bit packed), DC subcarrier nulling, and pilot subcarrier locations vary depending on channel bandwidth (HT20 vs HT40). Until the physical device is plugged in and raw byte dumps are inspected, host-side I/Q calculations must be treated as uncalibrated.

### Required Hardware Adapter Interface
When the ESP32-S3 hardware arrives, implement a dual-mode adapter in `backend/app/simulation/source.py`:
- `RawCsvSerialSource`: Parses `CSI_DATA` CSV when running raw collector firmware.
- `HmsJsonSerialSource`: Parses `HMS:{...}` JSON lines when running `wifi_sensing_demo`.

---

## 6. Frontend Integration Instructions

The React engineer can integrate immediately without needing access to backend code:

1. **API Contract**: Read [`backend/API_CONTRACT.md`](file:///d:/rudra/WAVEGUARD/backend/API_CONTRACT.md) for full endpoint specifications, TypeScript interfaces, and hook examples.
2. **Backend Server Startup**:
   ```powershell
   cd d:\rudra\WAVEGUARD
   .\data_pipeline\venv\Scripts\Activate.ps1
   python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
   ```
3. **Swagger Interactive Docs**: Open `http://localhost:8000/docs` in any browser.
4. **WebSocket Connection**: Connect to `ws://localhost:8000/ws/live`.
5. **Scenario Control**: Use `POST /api/v1/system/simulation/scenario?mode={empty|stationary|movement|cycle}` to test frontend dashboard transitions.

---

## 7. Remaining Tasks for Physical Deployment

1. **Procure ESP32-S3 Hardware**: Acquire ESP32-S3 development boards with external antenna connectors (IPEX) for optimal multi-path sensitivity.
2. **Capture Real Serial Traces**: Connect via UART (921,600 baud), capture 1,000 raw lines, and verify whether the stream outputs `CSI_DATA` CSV or `HMS:` JSON.
4. **Physical ESP32-S3 HMS Integration & Replay Pipeline (Completed 2026-12-01)**:
   - Added `backend/app/sources/hms_parser.py` for strict validation of `HMS:` JSON lines (handling UTF-16LE/UTF-8 captures and safely discarding corrupted/ESP-LOG lines).
   - Added `backend/app/sources/hms_serial_source.py` with `WAVEGUARD_SERIAL_PORT`, `WAVEGUARD_SERIAL_BAUDRATE` (default `921600` per firmware `sdkconfig`), and `WAVEGUARD_SERIAL_TIMEOUT` (default `1.0s`), non-blocking reader thread, and safe disconnect/recovery.
   - Added `backend/app/sources/hms_replay_source.py` preserving sample order and `ts_ms` timing, strictly tagged as `replay` / `is_simulated=true`.
   - Enforced strict motion vs presence separation: when `train_thresholds_valid=false`, `presence_state="UNKNOWN"` and `confidence=null`, even when `motion_status=true`.
   - Verified 45/45 automated backend tests and end-to-end replay integration against `waveguard_test.txt` (873 HMS samples). See [`HARDWARE_INTEGRATION.md`](file:///d:/rudra/WAVEGUARD/HARDWARE_INTEGRATION.md).
   - Calibrate motion threshold $\text{variance}$ and occupancy threshold $\text{variance}$ to fit the physical RF environment.
4. **Offline ML Evaluation**: Train Random Forest / 1D-CNN classifiers on labeled recordings and report genuine accuracy/precision/recall scores in `GET /api/v1/model/metrics`.
