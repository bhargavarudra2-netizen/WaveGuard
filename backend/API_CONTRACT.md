# WAVEGUARD — Frontend Integration API Contract
Version: `0.1.0`  
Protocol: HTTP/1.1 REST & WebSocket (RFC 6455)  
Default Base URL: `http://localhost:8000`  
Live WebSocket URL: `ws://localhost:8000/ws/live`  
Interactive OpenAPI UI: `http://localhost:8000/docs`

---

## 1. Core Principles & State Semantics

WaveGuard detects human presence using RF Channel State Information (CSI). The backend explicitly decouples **Occupancy** from **Motion**:

### Occupancy State (`occupancy`)
Represents the presence of a human in the monitored zone, regardless of whether they are moving:
- `"occupied"`: Human body presence detected (includes stationary sitting, resting, or active movement).
- `"empty"`: Monitored environment is quiescent; multipath channel matches the empty-room baseline.
- `"uncertain"`: Sensor initialization, calibration window filling, or signal variance in hysteresis boundary.

### Motion State (`motion`)
Represents dynamic kinetic movement within the space:
- `"active"`: High-energy physical movement (walking, gesturing, falling, displacement).
- `"inactive"`: No dynamic movement (room is quiet, or an occupant is sitting stationary/breathing).

> **Frontend Rule**: Never equate `motion: "inactive"` with an empty room. A stationary person is properly represented as `occupancy: "occupied"` and `motion: "inactive"`.

---

## 2. Global Request & Response Conventions

- **Timestamps**: All timestamps are formatted as ISO 8601 strings in local time with microsecond resolution (e.g. `2026-11-29T20:24:42.249309`).
- **Simulated Data Indicator**: Every detection and telemetry object contains `is_simulated: boolean`. When `true`, the data originates from synthetic generation rather than physical ESP32-S3 hardware.
- **CORS Support**: The backend allows cross-origin requests from `http://localhost:3000`, `http://localhost:5173`, `http://127.0.0.1:3000`, `http://127.0.0.1:5173`, and `http://localhost:8080`.

---

## 3. REST API Specification

### 3.1 Root Discovery
- **Method / Endpoint**: `GET /`
- **Description**: Returns backend identity and service links.
- **Request Parameters**: None.
- **Success Response (`200 OK`)**:
  ```json
  {
    "name": "WAVEGUARD Backend",
    "version": "0.1.0",
    "status": "online",
    "docs_url": "/docs",
    "api_prefix": "/api/v1",
    "websocket_url": "/ws/live"
  }
  ```

---

### 3.2 System Status
- **Method / Endpoint**: `GET /api/v1/system/status`
- **Description**: Returns backend health, hardware connection status, data source, service uptime, and data stream staleness indicators.
- **Request Parameters**: None.
- **Success Response (`200 OK`)**:
  ```json
  {
    "backend_status": "running",
    "device_connection_status": "simulated",
    "data_source": "simulated",
    "detection_engine_status": "active",
    "uptime_seconds": 142.85,
    "started_at": "2026-11-29T20:24:40.692099",
    "data_stale": false,
    "last_packet_received_at": "2026-11-29T20:24:42.248840",
    "seconds_since_last_packet": 0.12
  }
  ```
  - `device_connection_status`: `"simulated"` | `"replay"` | `"connecting"` | `"connected"` | `"disconnected"` | `"stale"`
  - `data_source`: `"simulated"` | `"hardware"` | `"replay"`
  - `detection_engine_status`: `"active"` | `"stopped"`
  - `data_stale`: `boolean` — `true` if no packet has arrived for $> 3.0$ seconds.
  - `last_packet_received_at`: `string | null` — ISO 8601 timestamp of last received packet arrival.
  - `seconds_since_last_packet`: `number | null` — Elapsed seconds measured via monotonic clock.
  - Optional HMS / Replay metadata: `source_mode`, `serial_port`, `baudrate`, `replay_file`, `replay_speed`, `replay_state`, `replay_index`, `replay_total`, `last_error`.

---

### 3.3 System Control: Start Processing
- **Method / Endpoint**: `POST /api/v1/system/start`
- **Description**: Starts the CSI data ingestion, feature extraction, and detection evaluation loop.
- **Request Parameters**: None.
- **Success Response (`200 OK`)**:
  ```json
  {
    "status": "success",
    "message": "WaveGuard data processing service started.",
    "data_source": "simulated",
    "engine_running": true
  }
  ```

---

### 3.4 System Control: Stop Processing
- **Method / Endpoint**: `POST /api/v1/system/stop`
- **Description**: Safely pauses data acquisition, disconnects the active stream, and logs a device disconnection event.
- **Request Parameters**: None.
- **Success Response (`200 OK`)**:
  ```json
  {
    "status": "success",
    "message": "WaveGuard data processing service stopped.",
    "data_source": "simulated",
    "engine_running": false
  }
  ```

---

### 3.5 Simulation Scenario Override (Development / Testing)
- **Method / Endpoint**: `POST /api/v1/system/simulation/scenario`
- **Description**: Overrides the active simulation environment mode. Allows frontend engineers to manually test empty room, stationary person, or movement states without waiting for the automated cycle.
- **Query Parameters**:
  - `mode` *(string, required)*: Must be one of `empty`, `stationary`, `movement`, `cycle`.
- **Success Response (`200 OK`)**:
  ```json
  {
    "status": "success",
    "message": "Simulation scenario switched to 'movement'.",
    "mode": "movement"
  }
  ```
- **Error Response (`422 Unprocessable Entity`)**:
  ```json
  {
    "detail": [
      {
        "type": "enum",
        "loc": ["query", "mode"],
        "msg": "Input should be 'empty', 'stationary', 'movement' or 'cycle'",
        "input": "invalid_mode"
      }
    ]
  }
  ```
- **Error Response (`400 Bad Request`)**: Returned if hardware mode is active.
  ```json
  {
    "detail": "Active source is not a simulator. Cannot switch simulation scenario."
  }
  ```

---

### 3.6 Current Detection
- **Method / Endpoint**: `GET /api/v1/detection/current`
- **Description**: Returns the latest real-time occupancy and motion assessment.
- **Request Parameters**: None.
- **Normal Success Response (`200 OK`)**:
  ```json
  {
    "occupancy": "occupied",
    "motion": "inactive",
    "confidence": 0.88,
    "timestamp": "2026-11-29T20:24:42.249309",
    "is_simulated": true,
    "details": {
      "reason": "stationary_presence_detected",
      "smoothed_variance": 2.415,
      "motion_threshold": 6.0,
      "occupancy_threshold": 1.8
    }
  }
  ```
- **HMS Hardware / Replay Response (`200 OK`)** (When ESP32-S3 HMS stream or replay is active and presence thresholds are uncalibrated):
  ```json
  {
    "occupancy": "uncertain",
    "motion": "active",
    "motion_state": "ACTIVE",
    "presence_state": "UNKNOWN",
    "confidence": null,
    "timestamp": "2026-12-01T14:50:12.100000",
    "is_simulated": false,
    "data_source": "hardware",
    "details": {
      "reason": "presence_training_thresholds_invalid",
      "firmware_state_name": "ACTIVE",
      "init_stage_name": "STABLE",
      "jitter_value": 0.050157,
      "wander_value": 0.0,
      "smooth_scaled": 2970670,
      "enter_level_scaled": 2610351,
      "exit_level_scaled": 2202399,
      "train_thresholds_valid": false,
      "train_status_name": "NONE",
      "train_sample_count": 0
    }
  }
  ```
- **Stale Stream Response (`200 OK`)** (When no packets arrive for $> 3.0$ seconds):
  ```json
  {
    "occupancy": "uncertain",
    "motion": "inactive",
    "confidence": null,
    "timestamp": "2026-11-29T20:24:45.312000",
    "is_simulated": true,
    "details": {
      "reason": "stale_data_timeout",
      "seconds_since_last_packet": 3.12,
      "motion_threshold": 6.0,
      "occupancy_threshold": 1.8
    }
  }
  ```
  > **Note**: In a stale state, `confidence` is strictly set to `null` to avoid misleading the dashboard with outdated scores. `occupancy` is marked `uncertain`, and `motion` is forced to `inactive`.

---

### 3.7 Detection History
- **Method / Endpoint**: `GET /api/v1/detection/history`
- **Description**: Fetches recent historical detection snapshots ordered newest to oldest.
- **Query Parameters**:
  - `limit` *(integer, optional, default=50, min=1, max=500)*: Max records to return.
- **Success Response (`200 OK`)**:
  ```json
  {
    "records": [
      {
        "id": 142,
        "timestamp": "2026-11-29T20:24:42.249309",
        "occupancy": "occupied",
        "motion": "active",
        "confidence": 0.95,
        "is_simulated": true
      },
      {
        "id": 141,
        "timestamp": "2026-11-29T20:24:41.249000",
        "occupancy": "occupied",
        "motion": "inactive",
        "confidence": 0.85,
        "is_simulated": true
      }
    ],
    "total": 2
  }
  ```

---

### 3.8 Latest RF Signal Telemetry
- **Method / Endpoint**: `GET /api/v1/signal/latest`
- **Description**: Returns physical signal indicators including packet rate, RSSI, and subcarrier features.
- **Request Parameters**: None.
- **Success Response (`200 OK`)**:
  ```json
  {
    "rssi": -46,
    "packet_rate_hz": 5.2,
    "csi_features": {
      "mean_amplitude": 50.711,
      "variance": 0.834,
      "dynamic_ratio": 0.018,
      "subcarrier_count": 64
    },
    "timestamp": "2026-11-29T20:24:42.248840",
    "data_source": "simulated",
    "is_simulated": true
  }
  ```

---

### 3.9 Event Audit Log
- **Method / Endpoint**: `GET /api/v1/events`
- **Description**: Returns recent discrete transition events (e.g. motion started, occupancy changed).
- **Query Parameters**:
  - `limit` *(integer, optional, default=50, min=1, max=200)*
- **Success Response (`200 OK`)**:
  ```json
  {
    "events": [
      {
        "id": 12,
        "event_type": "motion_started",
        "description": "Motion activity detected in monitored zone.",
        "timestamp": "2026-11-29T20:24:42.100200",
        "metadata": {
          "motion": "active"
        }
      },
      {
        "id": 11,
        "event_type": "occupancy_changed",
        "description": "Room occupancy transitioned from empty to occupied.",
        "timestamp": "2026-11-29T20:24:41.162472",
        "metadata": {
          "previous": "empty",
          "current": "occupied"
        }
      }
    ],
    "total": 2
  }
  ```
  - Possible `event_type` values:
    - `"motion_started"`
    - `"motion_stopped"`
    - `"occupancy_changed"`
    - `"device_connected"`
    - `"device_disconnected"`
    - `"data_stream_stale"` (Emitted once when watchdog threshold triggers)
    - `"data_stream_recovered"` (Emitted once when new packets resume after an outage)
    - `"replay_started"`
    - `"replay_stopped"`

---

### 3.10 Model Evaluation Information
- **Method / Endpoint**: `GET /api/v1/model/metrics`
- **Description**: Returns model status and evaluation metrics. In adherence to transparency guidelines, no synthetic metrics are manufactured.
- **Request Parameters**: None.
- **Success Response (`200 OK`)**:
  ```json
  {
    "model_name": "WaveGuard-CSI-Heuristic-Engine-v0.1",
    "status": "heuristic_temporal_variance",
    "evaluation_data_available": false,
    "metrics": null,
    "note": "Hardware pending: Evaluation metrics (accuracy, precision, recall, F1) are strictly omitted until physical ESP32-S3 testbed recordings are calibrated."
  }
  ```

---

### 3.11 Device Information
- **Method / Endpoint**: `GET /api/v1/device/info`
- **Description**: Returns sensing hardware node identity, firmware information, and wireless channel.
- **Request Parameters**: None.
- **Success Response (`200 OK`)**:
  ```json
  {
    "device_id": "VIRTUAL-ESP32S3-01",
    "name": "ESP32-S3 Wi-Fi CSI Sensing Node",
    "connection_status": "simulated",
    "firmware_version": "esp-csi-simulated-v1.0",
    "data_source": "simulated",
    "mac_address": "1A:2B:3C:4D:5E:6F",
    "channel": 6
  }
  ```

---

### 3.12 Switch Data Source (`simulated` | `hardware` | `replay`)
- **Method / Endpoint**: `POST /api/v1/system/source`
- **Description**: Atomically stops the current acquisition loop and switches between synthetic CSI simulation, live ESP32-S3 HMS serial telemetry, or saved HMS log file replay.
- **Request Body (`application/json`)**:
  ```json
  {
    "source": "replay",
    "serial_port": "COM9",
    "baudrate": 921600,
    "replay_file": "esp-csi/examples/esp-radar/wifi_sensing_demo/waveguard_test.txt",
    "replay_speed": 1.0,
    "replay_loop": false,
    "auto_start": true
  }
  ```
- **Success Response (`200 OK`)**:
  ```json
  {
    "status": "success",
    "message": "Loaded 873 HMS samples from 'esp-csi/examples/esp-radar/wifi_sensing_demo/waveguard_test.txt'.",
    "data_source": "replay",
    "device_connection_status": "replay",
    "engine_running": true,
    "last_error": null
  }
  ```
- **Error Responses**:
  - `400 Bad Request`: Missing COM port (`WAVEGUARD_SERIAL_PORT` unset), missing/empty replay file, or invalid parameters.
  - `404 Not Found`: Replay file does not exist.

---

### 3.13 Discover Saved HMS Replay Files
- **Method / Endpoint**: `GET /api/v1/system/replay/files`
- **Description**: Discovers `.txt`, `.log`, and `.jsonl` files under the workspace containing `HMS:` lines.
- **Success Response (`200 OK`)**:
  ```json
  {
    "files": [
      {
        "name": "waveguard_test.txt",
        "path": "esp-csi/examples/esp-radar/wifi_sensing_demo/waveguard_test.txt",
        "size_bytes": 1365246
      }
    ],
    "total": 1
  }
  ```

---

### 3.14 Discover Host Serial Ports
- **Method / Endpoint**: `GET /api/v1/device/ports`
- **Description**: Enumerates available COM/UART ports via `pyserial` without opening them.
- **Success Response (`200 OK`)**:
  ```json
  {
    "ports": [
      {
        "device": "COM9",
        "description": "USB-Enhanced-SERIAL CH343 (COM9)",
        "hwid": "USB VID:PID=1A86:55D3...",
        "manufacturer": "wch.cn",
        "vid": "0x1A86",
        "pid": "0x55D3"
      }
    ],
    "total": 1
  }
  ```

---

## 4. WebSocket Live Stream Specification

- **Endpoint**: `ws://localhost:8000/ws/live`
- **Protocol**: Raw JSON over WebSocket text frames.
- **Envelope Standard**: Every message received by the client contains three fields:
  ```json
  {
    "type": "string",
    "timestamp": "ISO-8601 string",
    "data": { ... }
  }
  ```

### 4.1 Message Types

#### Type: `initial_state` (Sent immediately upon connection)
```json
{
  "type": "initial_state",
  "timestamp": "2026-11-29T20:24:40.700100",
  "data": {
    "system": {
      "backend_status": "running",
      "device_connection_status": "simulated",
      "data_source": "simulated",
      "detection_engine_status": "active",
      "uptime_seconds": 1.2,
      "started_at": "2026-11-29T20:24:40.692099"
    },
    "detection": {
      "occupancy": "empty",
      "motion": "inactive",
      "confidence": 0.92,
      "timestamp": "2026-11-29T20:24:40.700000",
      "is_simulated": true,
      "details": { "reason": "channel_quiescent_empty_room" }
    },
    "signal": {
      "rssi": -45,
      "packet_rate_hz": 5.0,
      "csi_features": {
        "mean_amplitude": 50.1,
        "variance": 0.8,
        "dynamic_ratio": 0.018,
        "subcarrier_count": 64
      },
      "timestamp": "2026-11-29T20:24:40.700000",
      "data_source": "simulated",
      "is_simulated": true
    }
  }
}
```

#### Type: `live_update` (Streamed periodically at ~5 Hz)
```json
{
  "type": "live_update",
  "timestamp": "2026-11-29T20:24:42.249309",
  "data": {
    "detection": {
      "occupancy": "occupied",
      "motion": "active",
      "confidence": 0.96,
      "timestamp": "2026-11-29T20:24:42.249309",
      "is_simulated": true,
      "details": {
        "reason": "active_human_movement",
        "smoothed_variance": 11.45,
        "motion_threshold": 6.0,
        "occupancy_threshold": 1.8
      }
    },
    "signal": {
      "rssi": -51,
      "packet_rate_hz": 5.1,
      "csi_features": {
        "mean_amplitude": 48.2,
        "variance": 12.3,
        "dynamic_ratio": 0.072,
        "subcarrier_count": 64
      },
      "timestamp": "2026-11-29T20:24:42.248840",
      "data_source": "simulated",
      "is_simulated": true
    },
    "system": {
      "backend_status": "running",
      "device_connection_status": "simulated",
      "data_source": "simulated",
      "detection_engine_status": "active",
      "uptime_seconds": 3.2,
      "started_at": "2026-11-29T20:24:40.692099"
    }
  }
}
```

#### Type: `event` (Streamed on state transition)
```json
{
  "type": "event",
  "timestamp": "2026-11-29T20:24:42.100200",
  "data": {
    "id": 15,
    "event_type": "motion_started",
    "description": "Motion activity detected in monitored zone.",
    "timestamp": "2026-11-29T20:24:42.100200",
    "metadata": { "motion": "active" }
  }
}
```

#### Heartbeat (Ping / Pong)
- Client sends text frame: `"ping"`
- Server replies:
  ```json
  {
    "type": "pong",
    "timestamp": "2026-11-29T20:24:45.000000",
    "data": {}
  }
  ```

---

## 5. React Integration Implementation Guide

### TypeScript Types Reference
```typescript
export type OccupancyState = 'occupied' | 'empty' | 'uncertain';
export type MotionState = 'active' | 'inactive';

export interface DetectionData {
  occupancy: OccupancyState;
  motion: MotionState;
  confidence: number | null;
  timestamp: string;
  is_simulated: boolean;
  details?: {
    reason?: string;
    smoothed_variance?: number;
    motion_threshold?: number;
    occupancy_threshold?: number;
  };
}

export interface SignalData {
  rssi: number | null;
  packet_rate_hz: number;
  csi_features: {
    mean_amplitude: number;
    variance: number;
    dynamic_ratio: number;
    subcarrier_count: number;
  };
  timestamp: string;
  data_source: 'simulated' | 'hardware';
  is_simulated: boolean;
}

export interface SystemData {
  backend_status: string;
  device_connection_status: 'connected' | 'disconnected' | 'simulated' | 'stale';
  data_source: 'simulated' | 'hardware';
  detection_engine_status: 'active' | 'stopped';
  uptime_seconds: number;
  started_at: string;
  data_stale: boolean;
  last_packet_received_at: string | null;
  seconds_since_last_packet: number | null;
}

export interface WaveGuardEvent {
  id: number;
  event_type: 'motion_started' | 'motion_stopped' | 'occupancy_changed' | 'device_connected' | 'device_disconnected' | 'data_stream_stale' | 'data_stream_recovered';
  description: string;
  timestamp: string;
  metadata?: Record<string, any>;
}
```

### React Custom Hook with Auto-Reconnect
```typescript
import { useEffect, useState, useRef, useCallback } from 'react';

export function useWaveGuardStream(url = 'ws://localhost:8000/ws/live') {
  const [detection, setDetection] = useState<DetectionData | null>(null);
  const [signal, setSignal] = useState<SignalData | null>(null);
  const [system, setSystem] = useState<SystemData | null>(null);
  const [recentEvents, setRecentEvents] = useState<WaveGuardEvent[]>([]);
  const [isConnected, setIsConnected] = useState<boolean>(false);
  const wsRef = useRef<WebSocket | null>(null);

  const connect = useCallback(() => {
    const ws = new WebSocket(url);
    wsRef.current = ws;

    ws.onopen = () => {
      setIsConnected(true);
    };

    ws.onmessage = (event) => {
      try {
        const msg = JSON.parse(event.data);
        if (msg.type === 'initial_state' || msg.type === 'live_update') {
          if (msg.data.detection) setDetection(msg.data.detection);
          if (msg.data.signal) setSignal(msg.data.signal);
          if (msg.data.system) setSystem(msg.data.system);
        } else if (msg.type === 'event') {
          setRecentEvents((prev) => [msg.data, ...prev.slice(0, 49)]);
        }
      } catch (err) {
        console.error('WS parse error:', err);
      }
    };

    ws.onclose = () => {
      setIsConnected(false);
      // Auto-reconnect after 2 seconds
      setTimeout(connect, 2000);
    };

    ws.onerror = (err) => {
      console.error('WebSocket error:', err);
      ws.close();
    };
  }, [url]);

  useEffect(() => {
    connect();
    return () => {
      if (wsRef.current) wsRef.current.close();
    };
  }, [connect]);

  return { detection, signal, system, recentEvents, isConnected };
}
```
