# WAVEGUARD — Frontend and Backend Contract Alignment Report

**Date**: 2026-12-01  
**Project**: WAVEGUARD (Privacy-Preserving RF Channel State Information Human Presence Detection)  
**Status**: Integrated, Type-Checked, Production-Built & Verified  
**Source of Truth**: `backend/API_CONTRACT.md`

---

## 1. Executive Summary

In adherence to architectural decision Option 2, the React frontend has been updated to consume the existing FastAPI backend API contract (`backend/API_CONTRACT.md`). The backend was treated as frozen and zero backend code or ESP-IDF firmware files were modified.

All outdated polling endpoints and schema discrepancies have been resolved. The application now uses REST for initial loading/history/controls and native WebSockets (`ws://localhost:8000/ws/live`) for real-time live telemetry, immediate state transitions, and stale-stream watchdog alerts.

---

## 2. Files Modified & Created

### A. New Architecture Files
1. **`frontend/src/types/api.ts`**:
   - Exact TypeScript definitions mapping 1:1 to backend Pydantic schemas (`schemas.py`).
   - Strong types for `OccupancyState` (`occupied`, `empty`, `uncertain`), `MotionState` (`active`, `inactive`), `DeviceConnectionStatus` (`connected`, `disconnected`, `simulated`, `stale`), `CsiFeatures`, `SignalInfoResponse`, and WebSocket message envelopes (`initial_state`, `live_update`, `event`, `pong`).
2. **`frontend/src/services/api.ts`**:
   - Typed asynchronous REST client communicating with all 10 documented endpoints (`/system/status`, `/detection/current`, `/detection/history`, `/signal/latest`, `/events`, `/device/info`, `/model/metrics`, `/system/start`, `/system/stop`, `/system/simulation/scenario`).
3. **`frontend/src/hooks/useWaveGuardSocket.ts`**:
   - Resilient WebSocket hook managing `ws://localhost:8000/ws/live`.
   - Built-in ping/pong heartbeat (10s interval), automatic reconnection with exponential backoff (1s–5s), live update routing, and proper unmount cleanup.
4. **`frontend/tests/integration.test.mjs`**:
   - End-to-end integration test runner orchestrating real backend process startup, 10 REST assertions, WebSocket handshakes, and graceful process shutdown.

### B. Modified Frontend Components & Services
5. **`frontend/src/types/dashboard.ts`**:
   - Aligned internal dashboard view models with backend contract semantics (strict decoupling of occupancy from motion).
   - Replaced raw synthetic waveform fields with extracted CSI signal features (`meanAmplitude`, `variance`, `dynamicRatio`, `subcarrierCount`, `packetRate`, `strength`).
6. **`frontend/src/App.tsx`**:
   - Replaced 1400ms REST interval polling with WebSocket streaming.
   - Initial snapshot fetched via REST on mount; fallback REST polling only active if WebSocket is disconnected.
   - Simulation scenario controls bound to `POST /api/v1/system/simulation/scenario?mode=...`.
   - Dynamic stale stream banner and watchdog alerts propagated through application state.
7. **`frontend/src/components/CommandCenter.tsx`**:
   - Replaced fabricated waveform chart with temporal mean amplitude feature timeline.
   - Scenario chips now control `OCC` (stationary), `EMP` (empty), and `CYC` (cycle).
   - Real-time watchdog timeout alert banner displayed when `data_stale` is triggered.
8. **`frontend/src/components/OccupancyCard.tsx`**:
   - Displays canonical states: `OCCUPIED`, `EMPTY`, `UNCERTAIN`.
   - Prominent watchdog alert banner showing last packet arrival timestamp and holding occupancy as `UNCERTAIN`.
   - Confidence bar gracefully renders `N/A (Stale / Calibrating)` when confidence is null.
   - Override buttons linked to `POST /api/v1/system/simulation/scenario`.
9. **`frontend/src/components/DetectionPanel.tsx`**:
   - Decoupled representation of Human Presence (`YES`/`NO`), Motion Activity (`DETECTED`/`NOT DETECTED`), and Channel Variance ($\sigma^2$).
   - Displays backend decision reason string (e.g. `channel_quiescent_empty_room`, `stationary_presence_detected`, `active_human_movement`, `stale_data_timeout`).
10. **`frontend/src/components/SignalMonitor.tsx`**:
    - Accurately renders temporal mean amplitude, RSSI in dBm, temporal variance, and packet ingestion rate in Hz.
    - Explicitly labels data as `⚠ SIMULATED CSI FEATURES` or `● PHYSICAL CSI STREAM`.
11. **`frontend/src/components/Views/SignalObservatoryView.tsx`**:
    - Eliminated synthetic random 64-subcarrier ripple generator.
    - Accurately plots multi-metric temporal dynamics: Mean Amplitude, Variance ($\sigma^2$), Dynamic-to-Static Ratio (DSR), and RSSI.
12. **`frontend/src/components/Views/AnalyticsView.tsx`**:
    - Uses real calculated variance and DSR from backend feature extractor.
13. **`frontend/src/components/Views/ActivityHistoryView.tsx` & `ActivityHistory.tsx`**:
    - Updated to render and filter backend event records (`motion_started`, `occupancy_changed`, `data_stream_stale`, etc.).
14. **`frontend/src/components/SystemStatus.tsx` & `SystemSettingsView.tsx`**:
    - Displays all 10 system and connection states: `Empty`, `Occupied`, `Uncertain`, `Motion active`, `Motion inactive`, `Connected`, `Disconnected`, `Stale`, `Simulated`, `Hardware`.
    - Corrected documented endpoint URLs.
15. **`frontend/src/components/Header.tsx` & `Sidebar.tsx`**:
    - Added stale status badges and live stream indicators.
16. **`frontend/src/data/simulation.ts`**:
    - Added event mapping helper `buildEventRecordEntry()` for incoming WebSocket events.
17. **`frontend/vite.config.ts`**:
    - Added WebSocket proxy entry (`/ws` -> `ws://localhost:8000`, `ws: true`).

---

## 3. Test & Verification Results

### A. TypeScript Typecheck & Production Build
```
> frontend@0.0.0 build
> tsc -b && vite build

vite v8.3.8 building client environment for production...
✓ 641 modules transformed.
dist/index.html                              0.65 kB │ gzip:   0.35 kB
dist/assets/waveguard-shield-BW4aJcyd.png  157.69 kB
dist/assets/index-DRJdFX8h.css              30.06 kB │ gzip:   5.35 kB
dist/assets/index-DBT_d6ob.js              707.63 kB │ gzip: 204.71 kB
✓ built in 620ms
```
- **Result**: **0 type errors, production bundle successfully generated.**

### B. Backend Regression Suite
```
pytest backend/tests
======================== 28 passed in 1.20s ========================
```
- **Result**: All 28 existing backend unit and watchdog tests continue passing.

### C. Live End-to-End Integration Suite (`node frontend/tests/integration.test.mjs`)
- **Backend Startup**: Uvicorn listening on `127.0.0.1:8000`.
- **REST Endpoints Verified**:
  - `GET /api/v1/system/status`: `200 OK` (backend_status: `running`, device: `simulated`, data_stale: `false`).
  - `GET /api/v1/detection/current`: `200 OK` (occupancy: `empty`, motion: `inactive`, is_simulated: `true`).
  - `GET /api/v1/signal/latest`: `200 OK` (mean_amplitude, variance, dynamic_ratio, packet_rate_hz).
  - `GET /api/v1/detection/history`: `200 OK` (history records array).
  - `GET /api/v1/events`: `200 OK` (event audit ledger).
  - `GET /api/v1/device/info`: `200 OK` (device_id: `VIRTUAL-ESP32S3-01`).
  - `GET /api/v1/model/metrics`: `200 OK` (evaluation_data_available: `false`).
  - `POST /api/v1/system/simulation/scenario?mode=movement`: `200 OK` (switched to `movement`).
  - `POST /api/v1/system/simulation/scenario?mode=empty`: `200 OK` (switched to `empty`).
- **WebSocket Feed Verified (`ws://127.0.0.1:8000/ws/live`)**:
  - Handshake successful.
  - `type="initial_state"` received and parsed.
  - Client `"ping"` responded with `type="pong"`.
  - `type="live_update"` received at 5 Hz with detection and signal features.
- **Result**: **All integration tests passed.**

---

## 4. System State Matrix Handling in the UI

| State | UI Visual Representation |
|---|---|
| **Empty** | `EMPTY` badge (Blue), `○` icon, quiescent baseline description. |
| **Occupied** | `OCCUPIED` badge (Green), `👤` icon, presence card highlighted. |
| **Uncertain** | `UNCERTAIN` badge (Red/Amber), `?` icon, confidence bar greyed/evaluating. |
| **Motion Active** | `〜` icon, `MOTION ACTIVE` chip, dynamic subtitle. |
| **Motion Inactive** | `—` icon, `MOTION INACTIVE` chip, stationary subtitle. |
| **Connected** | Green dot indicator on system status row. |
| **Disconnected** | Red dot indicator, fallback poller active, offline warnings. |
| **Stale** | Prominent warning banner, amber dot, displays last packet timestamp, confidence set to `N/A`. |
| **Simulated** | Blue pill `⚠ SIMULATED CSI FEATURES` / `Deterministic synthetic stream`. |
| **Hardware** | Green pill `● PHYSICAL RF SENSING` / `ESP32-S3 Serial Ingestion`. |

---

## 5. Hardware Integration Status & Unresolved Dependencies

- **Hardware Status**: ESP32-S3 hardware is currently pending procurement/delivery.
- **Verification Boundary**:
  - **Verified**: Full end-to-end integration between React frontend, WebSocket live feed, REST control plane, and Python simulator.
  - **Not Claimed**: Physical ESP32-S3 serial stream is not claimed to be verified because no physical microcontroller is connected.
- **Hardware Integration Next Steps**:
  1. Once physical ESP32-S3 boards arrive, flash firmware with ESP-IDF 5.5.6.
  2. Bind USB COM port in `HardwareSerialSource` (`data_source: "hardware"`).
  3. Activate raw per-subcarrier complex matrix ingestion over WebSocket.
