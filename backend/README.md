# WAVEGUARD — Backend Foundation

WaveGuard is a privacy-preserving human presence and motion detection system based on Wi-Fi Channel State Information (CSI). This directory contains the FastAPI backend service, signal processing pipeline, heuristic detection engine, and simulated CSI telemetry source.

---

## Architecture Overview

```
backend/
├── app/
│   ├── main.py                  # FastAPI application entry point, lifespan, & CORS configuration
│   ├── api/                     # REST routers & WebSocket connection hub
│   │   ├── routes_system.py     # System status & start/stop controls
│   │   ├── routes_detection.py  # Current detection state & history
│   │   ├── routes_signal.py     # Latest RF signal & CSI features
│   │   ├── routes_events.py     # State transition audit log
│   │   ├── routes_model.py      # Model metrics & evaluation status
│   │   ├── routes_device.py     # Hardware / virtual device metadata
│   │   ├── websocket.py         # /ws/live endpoint & client connection manager
│   │   └── deps.py              # FastAPI dependency injection helpers
│   ├── core/
│   │   ├── config.py            # Environment & app settings
│   │   └── state.py             # Global thread-safe state store & telemetry counters
│   ├── models/
│   │   └── schemas.py           # Pydantic v2 data models & validation schemas
│   ├── services/
│   │   ├── storage.py           # SQLite local storage (WAL mode) for events and history
│   │   ├── signal_processor.py  # Subcarrier feature extraction & temporal variance window
│   │   ├── detection_engine.py  # Rule-based detection differentiating occupancy vs motion
│   │   ├── event_service.py     # Transition tracker generating motion/occupancy events
│   │   └── data_manager.py      # Central coordinator managing data source & detection loop
│   └── simulation/
│       ├── base.py              # BaseCsiSource abstract interface & CsiPacket dataclass
│       └── source.py            # CsiSimulatorSource (64 subcarriers) & HardwareSerialSource stub
├── tests/                       # Pytest automated test suite
├── requirements.txt             # Python dependencies
└── README.md                    # Setup and integration documentation
```

---

## Quickstart (Windows PowerShell)

### 1. Environment Setup
```powershell
# Navigate to the project root
cd d:\rudra\WAVEGUARD

# Activate the virtual environment
.\data_pipeline\venv\Scripts\Activate.ps1

# Install backend dependencies
pip install -r backend\requirements.txt
```

### 2. Start the Backend Server
```powershell
python -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000 --reload
```
Once started, the following URLs will be active:
- **Interactive OpenAPI Documentation (Swagger UI)**: [http://localhost:8000/docs](http://localhost:8000/docs)
- **Alternative ReDoc**: [http://localhost:8000/redoc](http://localhost:8000/redoc)
- **Root Status**: [http://localhost:8000/](http://localhost:8000/)
- **Live WebSocket Stream**: `ws://localhost:8000/ws/live`

### 3. Run Automated Tests
```powershell
python -m pytest backend/tests -v
```

---

## API Endpoints Reference

### 1. System Status
- `GET /api/v1/system/status`
  - Returns backend status (`running`/`stopped`), device connection status, active data source (`simulated` or `hardware`), detection engine state, and uptime.
- `POST /api/v1/system/start`
  - Starts the data acquisition and detection loop.
- `POST /api/v1/system/stop`
  - Safely stops the processing loop and disconnects active data source.
- `POST /api/v1/system/simulation/scenario?mode={empty|stationary|movement|cycle}`
  - Allows manual forcing of simulation scenarios for frontend testing.

### 2. Detection
- `GET /api/v1/detection/current`
  - Returns the latest occupancy (`occupied`, `empty`, `uncertain`), motion (`active`, `inactive`), confidence score, timestamp, and `is_simulated: true`.
  - *Note: Occupancy and motion are distinct. A stationary person is reported as `occupancy: "occupied"` and `motion: "inactive"`.*
- `GET /api/v1/detection/history?limit=50`
  - Returns historical detection records with timestamps.

### 3. Signal Information
- `GET /api/v1/signal/latest`
  - Returns RSSI (dBm), packet rate (packets/sec), extracted CSI statistical features (mean amplitude, variance, dynamic-to-static ratio), and data source flag.

### 4. Events
- `GET /api/v1/events?limit=50`
  - Returns transition events: `motion_started`, `motion_stopped`, `occupancy_changed`, `device_connected`, `device_disconnected`.

### 5. Model Information
- `GET /api/v1/model/metrics`
  - Returns model architecture status. To prevent manufactured metrics, accuracy/precision/recall/F1 are reported as `null` with `evaluation_data_available: false` until real physical ESP32-S3 dataset recordings are validated.

### 6. Device Information
- `GET /api/v1/device/info`
  - Returns device identity, connection state, firmware identifier, and RF channel.

### 7. WebSocket Live Updates
- `WS /ws/live`
  - On connect: Sends initial snapshot containing system, detection, and signal status.
  - While running: Streams live updates at 5 Hz containing current detection, signal telemetry, and real-time event triggers.

---

## React Frontend Integration Guide

The backend includes pre-configured CORS middleware allowing `http://localhost:3000` (Create React App), `http://localhost:5173` (Vite), and other local origins.

### React Integration Example

```typescript
// useWaveGuardLive.ts
import { useEffect, useState } from 'react';

export interface DetectionState {
  occupancy: 'occupied' | 'empty' | 'uncertain';
  motion: 'active' | 'inactive';
  confidence: number;
  timestamp: string;
  is_simulated: boolean;
  details?: Record<string, any>;
}

export interface SignalState {
  rssi: number | null;
  packet_rate_hz: number;
  csi_features: {
    mean_amplitude: number;
    variance: number;
    dynamic_ratio: number;
    subcarrier_count: number;
  };
  timestamp: string;
  data_source: string;
}

export function useWaveGuardLive() {
  const [detection, setDetection] = useState<DetectionState | null>(null);
  const [signal, setSignal] = useState<SignalState | null>(null);
  const [connected, setConnected] = useState<boolean>(false);

  useEffect(() => {
    const ws = new WebSocket('ws://localhost:8000/ws/live');

    ws.onopen = () => {
      setConnected(true);
      console.log('Connected to WaveGuard live stream');
    };

    ws.onmessage = (event) => {
      try {
        const payload = JSON.parse(event.data);
        if (payload.type === 'initial_state' || payload.type === 'live_update') {
          if (payload.data?.detection) setDetection(payload.data.detection);
          if (payload.data?.signal) setSignal(payload.data.signal);
        } else if (payload.type === 'event') {
          console.log('WaveGuard event received:', payload.data);
        }
      } catch (err) {
        console.error('Error parsing WS message:', err);
      }
    };

    ws.onclose = () => {
      setConnected(false);
      console.log('WaveGuard WebSocket disconnected');
    };

    return () => {
      ws.close();
    };
  }, []);

  return { detection, signal, connected };
}
```

---

## Unfinished Hardware-Dependent Functionality

The following tasks are decoupled and ready to be integrated once physical ESP32-S3 hardware arrives:

1. **Physical UART Stream Integration**:
   - `backend/app/simulation/source.py` contains `HardwareSerialSource`. Once hardware is connected via USB/UART, the port (e.g. `COM5` or `/dev/ttyUSB0`) will be configured in `settings` or via a `/api/v1/system/configure` endpoint.
2. **Ground-Truth Calibration**:
   - Empty room RF baseline calibration in the target physical space.
   - Adjusting variance thresholds (`motion_threshold_variance` and `occupancy_threshold_variance`) according to the physical antenna gain and room dimensions.
3. **Phase Sanitization**:
   - Processing phase values ($Q/I$) requires Carrier Frequency Offset (CFO) and Sampling Time Offset (STO) linear unwrapping, which can only be verified against real hardware packet captures.
4. **Machine Learning Model Training & Metrics**:
   - Once labeled multi-day recordings in various environments are collected, classifiers (Random Forest / 1D-CNN) can be benchmarked and actual accuracy/precision/recall scores exposed in `GET /api/v1/model/metrics`.
