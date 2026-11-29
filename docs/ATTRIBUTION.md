# Third-Party Attribution & Licensing

The **WAVEGUARD** project incorporates firmware, data formats, and documentation from the official **Espressif Systems `esp-csi`** repository:

- **Original Repository**: [https://github.com/espressif/esp-csi](https://github.com/espressif/esp-csi)
- **Copyright Owner**: Espressif Systems (Shanghai) Co., Ltd.
- **Original License**: [Apache License 2.0](http://www.apache.org/licenses/LICENSE-2.0)
- **License Copy**: See [LICENSE-esp-csi.txt](./LICENSE-esp-csi.txt)

---

## Derived & Integrated Components

| Component in WAVEGUARD | Original Source in `esp-csi` | Description |
|---|---|---|
| `firmware/csi_recv` | `examples/get-started/csi_recv` | Receiver firmware capturing Wi-Fi CSI subcarriers and outputting structured CSV frames over UART. |
| `firmware/csi_send` | `examples/get-started/csi_send` | Transmitter firmware generating high-rate 802.11n broadcast packets. |
| `firmware/csi_recv_router` | `examples/get-started/csi_recv_router` | Receiver triggering CSI via router ICMP pings. |
| `firmware/wifi_sensing_demo` | `examples/esp-radar/wifi_sensing_demo` | Sensing demo utilizing `esp_wifi_sensing` component with FSM and LED control. |
| `signal_processing/csi_data_read_parse.py` | `examples/get-started/tools/csi_data_read_parse.py` | Python tool for serial reading and PyQt/pyqtgraph real-time visualization. |
| `signal_processing/csi_viewer.html` | `examples/get-started/tools/csi_viewer.html` | Browser-based offline CSI trace visualizer. |
| `docs/*.md` | `docs/en/*.md` | Theoretical and practical documentation on CSI, OFDM, and wireless channel models. |

---

## SPDX Identifiers

All files copied or adapted from Espressif Systems retain their original copyright notices:
```
SPDX-FileCopyrightText: 2021-2026 Espressif Systems (Shanghai) CO LTD
SPDX-License-Identifier: Apache-2.0
```

---

## Project Custom Components

All other modules in `frontend/`, `ml/`, and custom python simulation tools in `signal_processing/` are custom components developed for the **WAVEGUARD** college minor project.

