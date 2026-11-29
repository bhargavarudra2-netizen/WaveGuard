# WAVEGUARD Signal Processing Module

This directory contains parsing, filtering, feature extraction, and visualization tools for processing Wi-Fi Channel State Information (CSI).

---

## 1. Module Overview

| File | Purpose | Test Status |
|---|---|---|
| `csi_parser.py` | Standalone parser for official Espressif 25-column CSI CSV format. Decomposes raw I/Q bytes into subcarrier amplitudes & phases. | Tested & Verified |
| `csi_stream_simulator.py` | Virtual ESP32-S3 simulator. Generates synthetic CSI streams for `EMPTY`, `OCCUPIED_STATIONARY`, and `OCCUPIED_MOVING` states. | Tested & Verified |
| `csi_feature_extractor.py` | Statistical windowed feature extractor computing subcarrier variance, DSR, cross-subcarrier correlation, and Doppler indicators. | Tested & Verified |
| `csi_data_read_parse.py` | Official Espressif PyQt5/pyqtgraph real-time serial reading and plotting utility. | From upstream `esp-csi` |
| `csi_viewer.html` | Browser-based offline CSI trace visualizer. | From upstream `esp-csi` |
| `requirements.txt` | Python dependencies. | Documented |

---

## 2. Feature Extraction Pipeline

Given a sliding window of $N$ packets across $M$ subcarriers ($A_{t, k}$ where $t \in [1, N]$ and $k \in [1, M]$):

1. **Subcarrier Variance**:
   $$\sigma_k^2 = \frac{1}{N}\sum_{t=1}^N (A_{t, k} - \bar{A}_k)^2$$
2. **Mean Subcarrier Variance**:
   $$\bar{\sigma}^2 = \frac{1}{M}\sum_{k=1}^M \sigma_k^2$$
3. **Dynamic-to-Static Ratio (DSR)**:
   $$\text{DSR} = \frac{\bar{\sigma}^2}{\mu_A^2}$$
4. **Subcarrier Correlation**:
   Evaluates spatial coherence across adjacent subcarrier pairs. In undisturbed channels, adjacent subcarrier paths are highly correlated. Dynamic human motion decorrelates subcarrier response.

---

## 3. Running Self-Tests

Execute individual module self-tests directly:
```bash
python signal_processing/csi_parser.py
python signal_processing/csi_stream_simulator.py
python signal_processing/csi_feature_extractor.py
```

