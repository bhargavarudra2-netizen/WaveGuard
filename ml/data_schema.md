# WAVEGUARD Machine Learning & Data Contract Specification

This document defines the data contracts and interfaces connecting:
1. **Raw CSI Input**: Hardware or synthetic serial stream.
2. **Signal Processing Feature Vector**: Extracted metrics per analysis window.
3. **ML Classifier Output**: Categorical state and continuous confidence.
4. **Backend / Frontend JSON API**: Schema consumed by the React dashboard.

---

## 1. Raw CSI Input Schema (Espressif Format)

Every raw CSI packet contains 25 CSV columns:
```
type,id,mac,rssi,rate,sig_mode,mcs,bandwidth,smoothing,not_sounding,aggregation,stbc,fec_coding,sgi,noise_floor,ampdu_cnt,channel,secondary_channel,local_timestamp,ant,sig_len,rx_state,len,first_word,data
```
- **Key Raw Features**:
  - `rssi`: Signal strength in dBm (-100 to 0).
  - `noise_floor`: Background noise level in dBm.
  - `len`: Length of subcarrier byte payload (128 for HT20, 384 for HT40).
  - `data`: Array of raw interleaved I/Q signed integers: `[I0, Q0, I1, Q1, ...]`.
  - Subcarrier Amplitude: $A_k = \sqrt{I_k^2 + Q_k^2}$ for subcarrier $k$.
  - Subcarrier Phase: $\theta_k = \arctan2(Q_k, I_k)$.

---

## 2. Detection State Definitions

The system models human presence through three mutually exclusive states:

| State Code | Meaning | Presence | Movement | Physical Correlate |
|---|---|---|---|---|
| `EMPTY` | Empty Room | `false` | `false` | Ambient static RF propagation; variance is bounded by thermal noise. |
| `OCCUPIED_STATIONARY` | Present, Non-moving | `true` | `false` | Human sitting/sleeping; subtle periodic subcarrier phase/amplitude oscillation (~0.2–0.35 Hz) due to chest displacement. |
| `OCCUPIED_MOVING` | Present, Moving | `true` | `true` | Human walking, waving, standing; dynamic multi-subcarrier phase shifts and high amplitude variance. |

> **IMPORTANT PRINCIPLE**:
> Movement detection does not prove human presence. Mechanical fans, HVAC vibration, or moving objects can generate movement without human presence. Our pipeline evaluates both multi-subcarrier variance (motion) and periodic micro-doppler coherence (presence).

---

## 3. Extracted Feature Vector Schema

A sliding window of $N$ packets (default $N = 50$, corresponding to ~1 second at 50 Hz) is transformed into an 8-dimensional feature vector:

| Feature Name | Type | Formula / Description | State Separation Role |
|---|---|---|---|
| `mean_amplitude` | Float | $\mu_A = \frac{1}{M}\sum_{k=1}^M \bar{A}_k$ | Base path attenuation |
| `std_amplitude` | Float | Subcarrier-averaged standard deviation | Low in `EMPTY`, elevated in presence |
| `mean_variance` | Float | $\bar{\sigma}^2 = \frac{1}{M}\sum_{k=1}^M \text{Var}(A_k(t))$ | Primary motion indicator (very high in `OCCUPIED_MOVING`) |
| `max_subcarrier_var` | Float | $\max_k \text{Var}(A_k(t))$ | Peak sensitive subcarrier variance |
| `dsr` | Float | Dynamic-to-Static Ratio: $\text{Var}(A) / \text{Mean}(A)^2$ | Normalized fluctuation measure |
| `subcarrier_correlation` | Float | Mean pairwise Pearson correlation between adjacent subcarriers | High in static, low/decorrelated during complex motion |
| `hf_energy_ratio` | Float | Ratio of high-frequency power (>1 Hz) to total spectral power | Strong indicator of physical motion |
| `rssi_variance` | Float | Variance of RSSI across the window | Macro-scale disturbance measure |

---

## 4. Backend-to-Frontend Integration JSON Schema

The HTTP REST endpoint (`/api/v1/detection`) and WebSocket stream (`ws://<server>/ws/detection`) emit this JSON payload:

```json
{
  "presence": true,
  "movement": false,
  "state": "OCCUPIED_STATIONARY",
  "confidence": 0.88,
  "mode": "demo",
  "signal": 46.2,
  "subcarrier_count": 64,
  "variance": 1.45,
  "timestamp": "2026-11-24T18:30:00.000Z",
  "data_source": "SIMULATED",
  "disclaimer": "Simulated evaluation only. No physical hardware connected."
}
```

*Note*: The fields `presence`, `movement`, `confidence`, `mode`, and `signal` directly map to the frontend dashboard's `DetectionPayload` interface defined in `frontend/src/types/dashboard.ts`.

