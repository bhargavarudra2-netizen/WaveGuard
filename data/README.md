# WAVEGUARD Data Architecture & Governance

## 1. Directory Structure

```
data/
├── real/               <-- STRICTLY RESERVED for real ESP32-S3 physical captures
│   └── .gitkeep
├── simulated/          <-- Synthetic data generated for offline algorithm development
│   ├── empty_room_synthetic.csv
│   ├── occupied_stationary_synthetic.csv
│   └── occupied_moving_synthetic.csv
├── sample_csi_format.csv <-- Official Espressif CSV format reference
└── README.md
```

## 2. Strict Governance Policy

> **MANDATORY POLICY**:
> - Never represent synthetic CSI measurements as actual ESP32 recordings.
> - Never claim real-world detection accuracy, confidence metrics, or hardware validation based on synthetic data.
> - All synthetic files are tagged with explicit metadata indicating `DATA_ORIGIN: SYNTHETIC_GENERATOR`.
> - Once physical ESP32-S3 boards arrive, captured datasets will be stored in `data/real/` with complete recording environment notes (room dimensions, antenna orientation, AP location).

## 3. Data Format Standard (Espressif CSI Specification)

All CSI recordings (both real and synthetic) conform to the 25-column format produced by the Espressif `csi_recv` firmware over UART serial:

| Index | Field Name | Type | Description |
|---|---|---|---|
| 0 | `type` | String | Fixed identifier: `CSI_DATA` |
| 1 | `id` | Integer | Monotonic packet counter |
| 2 | `mac` | MAC String | Transmitter MAC address |
| 3 | `rssi` | Integer | Received Signal Strength Indicator in dBm |
| 4 | `rate` | Integer | Physical layer rate index |
| 5 | `sig_mode` | Integer | 0: Non-HT (Legacy), 1: HT (802.11n) |
| 6 | `mcs` | Integer | Modulation and Coding Scheme (0-7) |
| 7 | `bandwidth` | Integer | 0: 20MHz (HT20), 1: 40MHz (HT40) |
| 8-14 | `smoothing` to `sgi` | Integers | Hardware PHY flags |
| 15 | `noise_floor` | Integer | Noise floor level in dBm |
| 16-18 | `ampdu_cnt`, `channel`, `secondary_channel` | Integers | Wi-Fi channel configurations |
| 19 | `local_timestamp` | Integer | ESP32 microsecond timestamp |
| 20-23 | `ant`, `sig_len`, `rx_state`, `len` | Integers | Packet length & antenna metadata |
| 24 | `data` | Array String | Bracketed raw subcarrier bytes: `"[I0, Q0, I1, Q1, ...]"` |

## 4. Detection State Definitions

The ML and signal processing pipeline uses three distinct classification states:
- **`EMPTY`**: Room has no human presence. Channel exhibits only stationary ambient RF noise.
- **`OCCUPIED_STATIONARY`**: Human present in the room but not performing gross movements (e.g. sitting, reading, resting). Subtle periodic subcarrier perturbation (~0.2–0.35 Hz) caused by respiration.
- **`OCCUPIED_MOVING`**: Human present and actively moving (walking, gesturing). High-magnitude Doppler shifts and variance across multiple subcarriers.

*Note*: Movement detection does NOT automatically equal human presence. In physical environments, external mechanical vibrations, fans, or pets can induce motion without human occupancy.

