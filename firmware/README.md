# WAVEGUARD Firmware Module (ESP-IDF / ESP32-S3)

This directory contains the firmware components derived from the official Espressif `esp-csi` repository, tailored for the upcoming **ESP32-S3** hardware deployment.

---

## 1. Directory Overview

| Subfolder | Role | Use Case |
|---|---|---|
| `csi_recv/` | Primary Receiver | Flashed to receiving ESP32-S3. Intercepts Wi-Fi packets, extracts CSI, and streams CSV lines over UART (default: 921600 baud). |
| `csi_send/` | Dedicated Transmitter | Flashed to sending ESP32-S3. Emits high-rate 802.11n broadcast packets on Channel 11. |
| `csi_recv_router/` | Single-Device Receiver | Used when only one ESP32-S3 is available. Pings an existing Wi-Fi router to trigger return frames containing CSI. |
| `wifi_sensing_demo/` | Standalone Sensing Demo | Complete application demonstrating Espressif's `esp_wifi_sensing` component with FSM, active/inactive callbacks, and onboard LED indication. |

---

## 2. Hardware Compatibility (ESP32-S3)

* **Chipset**: ESP32-S3 (Dual-core Xtensa LX7 @ 240 MHz, 2.4 GHz 802.11 b/g/n, Vector Instructions).
* **Gain Control**: ESP32-S3 supports automatic gain control (`CONFIG_GAIN_CONTROL=1` in `app_main.c`) to minimize false variance caused by hardware AGC steps.
* **Antenna**: External IPEX antenna recommended over PCB trace antenna for superior multipath sensitivity and omnidirectional reception.

---

## 3. ESP-IDF Build & Flash Guide

Prerequisites:
* ESP-IDF v5.0 or later (v5.1 / v5.2 recommended).
* Set target to `esp32s3`.

### Flashing the Receiver (`csi_recv`):
```bash
cd c:\Waveguard\firmware\csi_recv
idf.py set-target esp32s3
idf.py build
idf.py -p COM_PORT -b 921600 flash monitor
```

### Flashing the Transmitter (`csi_send`):
```bash
cd c:\Waveguard\firmware\csi_send
idf.py set-target esp32s3
idf.py build
idf.py -p COM_PORT -b 921600 flash monitor
```

### Serial Output Configuration:
* **Baud Rate**: `921600` (recommended for high packet rates without buffer overflow).
* **Line Format**: `CSI_DATA,<id>,<mac>,<rssi>,<rate>,...[<subcarrier_data>]`
* Connect via UART0 (Pins TX: GPIO43, RX: GPIO44 on standard ESP32-S3 DevKit) or USB-UART bridge.
