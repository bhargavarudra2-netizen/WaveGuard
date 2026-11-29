import math
from collections import deque
from typing import List, Optional, Deque
from ..models.schemas import CsiFeatures
from ..simulation.base import CsiPacket


class CsiSignalProcessor:
    """
    Extracts statistical and temporal features from incoming CSI subcarrier amplitudes.
    Maintains a rolling temporal window to measure fluctuation dynamics over time.
    """

    def __init__(self, window_size: int = 15):
        self.window_size = window_size
        self._history: Deque[List[float]] = deque(maxlen=window_size)
        self._empty_baseline: Optional[List[float]] = None

    def reset(self) -> None:
        self._history.clear()
        self._empty_baseline = None

    def process_packet(self, packet: CsiPacket) -> CsiFeatures:
        subcarriers = packet.subcarriers
        n = len(subcarriers)
        if n == 0:
            return CsiFeatures(
                mean_amplitude=0.0,
                variance=0.0,
                dynamic_ratio=0.0,
                subcarrier_count=0
            )

        mean_amp = sum(subcarriers) / n
        subcarrier_var = sum((x - mean_amp) ** 2 for x in subcarriers) / n

        # Store in rolling temporal window
        self._history.append(subcarriers)

        # Compute temporal variance across time window for each subcarrier
        if len(self._history) >= 3:
            # Average temporal variance across all subcarriers
            temporal_variances = []
            for sc_idx in range(n):
                sc_series = [sample[sc_idx] for sample in self._history]
                sc_mean = sum(sc_series) / len(sc_series)
                sc_var = sum((val - sc_mean) ** 2 for val in sc_series) / len(sc_series)
                temporal_variances.append(sc_var)

            mean_temporal_variance = sum(temporal_variances) / len(temporal_variances)
            # Dynamic-to-Static Ratio (DSR)
            dynamic_ratio = math.sqrt(mean_temporal_variance) / (mean_amp + 1e-6)
        else:
            mean_temporal_variance = subcarrier_var * 0.1
            dynamic_ratio = 0.01

        return CsiFeatures(
            mean_amplitude=round(mean_amp, 3),
            variance=round(mean_temporal_variance, 3),
            dynamic_ratio=round(dynamic_ratio, 4),
            subcarrier_count=n
        )
