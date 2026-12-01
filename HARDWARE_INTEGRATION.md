# WAVEGUARD — Hardware & HMS Telemetry Integration Guide

**Target Hardware**: ESP32-S3-N16R8 (CH343 USB-to-UART Bridge)  
**Host OS**: Windows 11  
**Firmware**: `esp-csi/examples/esp-radar/wifi_sensing_demo` (ESP-IDF v5.5.6)  
**Baud Rate**: `921600` (verified in `sdkconfig`: `CONFIG_ESP_CONSOLE_UART_BAUDRATE=921600`, `CONFIG_MONITOR_BAUD=921600`)

---

## 1. Architecture Overview

The compiled `wifi_sensing_demo` firmware executes on-chip sensing via `esp_wifi_sensing` and emits structured JSON frames prefixed with `HMS:` over standard serial output alongside ordinary `ESP_LOG` lines. It does **not** emit 25-column `CSI_DATA` CSV rows.

```
[ESP32-S3 CH343 USB]  -- 921600 baud ("HMS:{...}") -->  HmsSerialSource (daemon thread)
                                                              |
[Saved HMS Log File]   -- ts_ms paced replay --------->  HmsReplaySource
                                                              |
[Synthetic CSI Sim]    -- 5 Hz deterministic --------->  CsiSimulatorSource
                                                              |
                                                              v
                                                         DataManager
                                                  (3.0s Monotonic Watchdog)
                                                              |
                                         +--------------------+--------------------+
                                         |                                         |
                                  DetectionEngine                             EventService + SQLite
                             (Motion vs Presence decoupled)               (motion / stale / replay logs)
                                         |
                                         v
                         FastAPI REST (/api/v1) + WebSocket (/ws/live)
                                         |
                                         v
                          React Observatory Dashboard (Command Center)
```

---

## 2. Serial Configuration (Environment Variables)

All serial settings are configurable via environment variables; **COM ports are never hardcoded**:

| Variable | Default | Description |
|---|---|---|
| `WAVEGUARD_SERIAL_PORT` | *Unset (`None`)* | Windows COM port (e.g. `COM9`) or Linux device path |
| `WAVEGUARD_SERIAL_BAUDRATE` | `921600` | Matches `CONFIG_ESP_CONSOLE_UART_BAUDRATE=921600` |
| `WAVEGUARD_SERIAL_TIMEOUT` | `1.0` | Serial read timeout in seconds |
| `WAVEGUARD_DATA_SOURCE` | `simulated` | Initial startup source: `simulated`, `hardware`, or `replay` |
| `WAVEGUARD_REPLAY_FILE` | *Unset (`None`)* | Default saved HMS log path when booting in `replay` mode |
| `WAVEGUARD_REPLAY_SPEED` | `1.0` | Replay speed multiplier (`0.05` – `50.0`) |
| `WAVEGUARD_STALE_TIMEOUT` | `3.0` | Watchdog silence threshold (seconds) |

---

## 3. Windows COM Port Discovery

Because Windows reassigns USB CH343 COM numbers across USB ports/reboots (previously `COM9`), verify the active port before starting hardware mode:

**PowerShell:**
```powershell
Get-CimInstance Win32_SerialPort | Select-Object DeviceID, Description
```
Or query the running backend API directly:
```powershell
Invoke-RestMethod http://localhost:8000/api/v1/device/ports
```

---

## 4. Starting the Backend & Frontend

### Start Backend (Default Simulator Mode)
```powershell
cd d:\rudra\WAVEGUARD
.\data_pipeline\venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

### Start Frontend
```powershell
cd d:\rudra\WAVEGUARD\frontend
npm run dev
```
Open `http://localhost:5173` in your browser.

---

## 5. Starting Replay Mode (No Hardware Needed)

### Option A — Via the React Dashboard UI
1. Open `http://localhost:5173`.
2. In the top Source Bar inside Command Center, choose **REPLAY (HMS LOG)**.
3. Select `esp-csi/examples/esp-radar/wifi_sensing_demo/waveguard_test.txt` from the dropdown.
4. Choose playback speed (e.g. `1.0x` or `2.0x`) and click **Start Replay**.

### Option B — Via Backend Startup Environment Variables
```powershell
cd d:\rudra\WAVEGUARD
$env:WAVEGUARD_DATA_SOURCE = "replay"
$env:WAVEGUARD_REPLAY_FILE = "esp-csi/examples/esp-radar/wifi_sensing_demo/waveguard_test.txt"
$env:WAVEGUARD_REPLAY_SPEED = "1.0"
.\data_pipeline\venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
```

### Option C — Via REST API at Runtime
```powershell
Invoke-RestMethod -Method Post -Uri "http://localhost:8000/api/v1/system/source" `
  -ContentType "application/json" `
  -Body '{"source":"replay","replay_file":"esp-csi/examples/esp-radar/wifi_sensing_demo/waveguard_test.txt","replay_speed":2.0,"auto_start":true}'
```

---

## 6. Connecting the Physical ESP32-S3

1. Close `idf.py monitor` or any other serial terminal holding the COM port (Windows allows only one open handle per COM port).
2. Connect the ESP32-S3 via the UART/CH343 USB port.
3. Either:
   - Use the React UI: select **HARDWARE (SERIAL)**, pick the detected CH343 COM port (`921600` baud), and click **Connect Hardware**, OR
   - Start backend directly in hardware mode:
     ```powershell
     cd d:\rudra\WAVEGUARD
     $env:WAVEGUARD_DATA_SOURCE = "hardware"
     $env:WAVEGUARD_SERIAL_PORT = "COM9"   # Replace with active CH343 COM port
     $env:WAVEGUARD_SERIAL_BAUDRATE = "921600"
     .\data_pipeline\venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 0.0.0.0 --port 8000
     ```

### Verifying Incoming HMS Messages
- Check `GET http://localhost:8000/api/v1/system/status`:
  - `data_source`: `"hardware"`
  - `device_connection_status`: `"connected"`
  - `data_stale`: `false`
- Check `GET http://localhost:8000/api/v1/signal/latest`:
  - `hms_telemetry` contains live `ts_ms`, `mac`, `motion_status`, `jitter_value`, `smooth_scaled`, `enter_level_scaled`, `exit_level_scaled`.
- Check `GET http://localhost:8000/api/v1/detection/current`:
  - `is_simulated`: `false`
  - `motion_state`: `"ACTIVE"` or `"INACTIVE"`
  - `presence_state`: `"UNKNOWN"` until firmware presence thresholds are calibrated (`train_thresholds_valid: true`).

---

## 7. Known Limitations

1. **Stationary Human Presence Not Calibrated Yet**: Observed firmware logs (`waveguard_test.txt`) show `train_thresholds_valid: false`, `train_sample_count: 0`, and `wander_value: 0.000000`. Consequently, WAVEGUARD strictly reports `presence_state: "UNKNOWN"` (`occupancy: "uncertain"`) in HMS mode and never promotes `motion_status: true` into stationary `PRESENT`.
2. **Serial Exclusive Access on Windows**: Running `idf.py monitor` at the same time as `HmsSerialSource` will fail with permission/access denied on the COM port.
3. **No Raw Subcarrier / RSSI in HMS Stream**: Because `wifi_sensing_demo` emits HMS envelope metrics rather than raw `CSI_DATA`, `rssi` and `csi_features` remain `null` during HMS hardware and replay modes.
