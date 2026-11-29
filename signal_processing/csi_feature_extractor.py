"""
csi_feature_extractor.py — CSI Signal Processing & Feature Extraction
===================================================================
Part of the WAVEGUARD Project.

Transforms a temporal sliding window of CSI packets into an 8-dimensional
statistical feature vector designed for presence and motion discrimination.

Features Extracted:
1. mean_amplitude:        Average subcarrier amplitude across window
2. std_amplitude:         Global standard deviation of subcarrier amplitudes
3. mean_variance:         Subcarrier-averaged temporal variance
4. max_subcarrier_var:    Peak subcarrier variance (sensitive multipath path)
5. dsr:                   Dynamic-to-Static Ratio (var / mean^2)
6. subcarrier_correlation:Mean Pearson correlation between adjacent subcarriers
7. hf_energy_ratio:       Ratio of fast sample-to-sample changes to total variance
8. rssi_variance:         Temporal variance of macro-scale RSSI values
"""

import math
from typing import Dict, List, Optional, Tuple, Any

try:
    import numpy as np
    HAS_NUMPY = True
except ImportError:
    HAS_NUMPY = False

try:
    from signal_processing.csi_parser import CSIPacket
except ImportError:
    from csi_parser import CSIPacket

FEATURE_NAMES = [
    'mean_amplitude',
    'std_amplitude',
    'mean_variance',
    'max_subcarrier_var',
    'dsr',
    'subcarrier_correlation',
    'hf_energy_ratio',
    'rssi_variance'
]


class CSIFeatureExtractor:
    """
    Extracts statistical and temporal features from windows of CSI packets.
    Window size default: 30-50 packets (~1 second at 30-50 Hz).
    """

    def __init__(self, window_size: int = 30):
        self.window_size = window_size
        self.packet_buffer: List[CSIPacket] = []

    def add_packet(self, packet: CSIPacket) -> Optional[Dict[str, float]]:
        """
        Add a packet to the rolling buffer.
        Returns extracted feature dict if buffer reaches window_size, else None.
        """
        self.packet_buffer.append(packet)
        if len(self.packet_buffer) > self.window_size:
            self.packet_buffer.pop(0)

        if len(self.packet_buffer) == self.window_size:
            return self.extract_features(self.packet_buffer)
        return None

    @staticmethod
    def extract_features(window: List[CSIPacket]) -> Dict[str, float]:
        """
        Extract feature dictionary from a fixed list of CSIPackets.
        """
        if not window:
            return {name: 0.0 for name in FEATURE_NAMES}

        # Build 2D amplitude matrix: shape (N_packets, M_subcarriers)
        amplitudes = [pkt.amplitudes for pkt in window]
        rssi_list = [float(pkt.rssi) for pkt in window]

        n_packets = len(amplitudes)
        if n_packets == 0 or len(amplitudes[0]) == 0:
            return {name: 0.0 for name in FEATURE_NAMES}

        m_subcarriers = len(amplitudes[0])

        if HAS_NUMPY:
            amp_matrix = np.array(amplitudes, dtype=np.float64)  # (N, M)
            rssi_arr = np.array(rssi_list, dtype=np.float64)

            # 1. Global mean & std
            mean_amp = float(np.mean(amp_matrix))
            std_amp = float(np.std(amp_matrix))

            # 2. Per-subcarrier variance across time (axis 0)
            subcarrier_vars = np.var(amp_matrix, axis=0)
            mean_variance = float(np.mean(subcarrier_vars))
            max_subcarrier_var = float(np.max(subcarrier_vars))

            # 3. Dynamic-to-Static Ratio (DSR)
            dsr = mean_variance / (mean_amp * mean_amp + 1e-8)

            # 4. Correlation between adjacent subcarriers
            # In stationary states, adjacent subcarriers correlate strongly
            correlations = []
            for k in range(m_subcarriers - 1):
                std_k1 = np.std(amp_matrix[:, k])
                std_k2 = np.std(amp_matrix[:, k + 1])
                if std_k1 > 1e-6 and std_k2 > 1e-6:
                    corr = np.corrcoef(amp_matrix[:, k], amp_matrix[:, k + 1])[0, 1]
                    if not np.isnan(corr):
                        correlations.append(corr)
            subcarrier_corr = float(np.mean(correlations)) if correlations else 0.5

            # 5. High-frequency energy ratio (first difference proxy for motion Doppler)
            diffs = np.diff(amp_matrix, axis=0)
            hf_var = float(np.mean(np.var(diffs, axis=0)))
            hf_energy_ratio = hf_var / (mean_variance + 1e-8)

            # 6. RSSI variance
            rssi_variance = float(np.var(rssi_arr))

        else:
            # Pure Python fallback
            flat_amps = [v for row in amplitudes for v in row]
            mean_amp = sum(flat_amps) / len(flat_amps)
            variance_global = sum((x - mean_amp) ** 2 for x in flat_amps) / len(flat_amps)
            std_amp = math.sqrt(variance_global)

            # Subcarrier variances
            subcarrier_vars = []
            for col in range(m_subcarriers):
                col_vals = [amplitudes[row][col] for row in range(n_packets)]
                col_mean = sum(col_vals) / len(col_vals)
                col_var = sum((x - col_mean) ** 2 for x in col_vals) / len(col_vals)
                subcarrier_vars.append(col_var)

            mean_variance = sum(subcarrier_vars) / len(subcarrier_vars)
            max_subcarrier_var = max(subcarrier_vars)
            dsr = mean_variance / (mean_amp * mean_amp + 1e-8)
            subcarrier_corr = 0.5

            # First difference
            diff_vars = []
            for col in range(m_subcarriers):
                diffs = [amplitudes[r + 1][col] - amplitudes[r][col] for r in range(n_packets - 1)]
                d_mean = sum(diffs) / len(diffs)
                d_var = sum((d - d_mean) ** 2 for d in diffs) / len(diffs)
                diff_vars.append(d_var)
            hf_var = sum(diff_vars) / len(diff_vars)
            hf_energy_ratio = hf_var / (mean_variance + 1e-8)

            rssi_mean = sum(rssi_list) / len(rssi_list)
            rssi_variance = sum((r - rssi_mean) ** 2 for r in rssi_list) / len(rssi_list)

        return {
            'mean_amplitude': round(mean_amp, 4),
            'std_amplitude': round(std_amp, 4),
            'mean_variance': round(mean_variance, 4),
            'max_subcarrier_var': round(max_subcarrier_var, 4),
            'dsr': round(dsr, 6),
            'subcarrier_correlation': round(subcarrier_corr, 4),
            'hf_energy_ratio': round(hf_energy_ratio, 4),
            'rssi_variance': round(rssi_variance, 4),
        }

    @staticmethod
    def features_to_vector(features: Dict[str, float]) -> List[float]:
        """Convert feature dict into an ordered list matching FEATURE_NAMES."""
        return [features[name] for name in FEATURE_NAMES]


if __name__ == '__main__':
    print("[TEST] Running csi_feature_extractor self-test...")
    try:
        from signal_processing.csi_stream_simulator import CSIStreamSimulator
        from signal_processing.csi_parser import parse_csi_line
    except ImportError:
        from csi_stream_simulator import CSIStreamSimulator
        from csi_parser import parse_csi_line

    sim = CSIStreamSimulator(sample_rate_hz=50.0)

    for test_state in ("EMPTY", "OCCUPIED_STATIONARY", "OCCUPIED_MOVING"):
        window = []
        for i in range(30):
            line, _ = sim.generate_packet(state=test_state, t_step=i * 0.02)
            pkt = parse_csi_line(line, is_synthetic=True)
            if pkt:
                window.append(pkt)

        feats = CSIFeatureExtractor.extract_features(window)
        vec = CSIFeatureExtractor.features_to_vector(feats)
        assert len(vec) == 8
        print(f"[{test_state}] Mean Variance={feats['mean_variance']} | DSR={feats['dsr']} | Max Var={feats['max_subcarrier_var']}")

    print("[SUCCESS] csi_feature_extractor unit test passed cleanly.")
