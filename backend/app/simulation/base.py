from abc import ABC, abstractmethod
from typing import Optional, List, Dict, Any
from dataclasses import dataclass, field
from datetime import datetime


@dataclass
class CsiPacket:
    timestamp: str = field(default_factory=lambda: datetime.now().isoformat())
    mac: str = "AA:BB:CC:DD:EE:FF"
    channel: int = 6
    rssi: Optional[int] = -45
    subcarriers: List[float] = field(default_factory=list)
    raw_iq: Optional[List[int]] = None
    packet_id: int = 0
    is_simulated: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)


class BaseCsiSource(ABC):
    """Abstract base class for CSI data sources (hardware or simulated)."""

    @abstractmethod
    async def connect(self) -> bool:
        """Establish connection to data stream."""
        pass

    @abstractmethod
    async def disconnect(self) -> None:
        """Disconnect and cleanup resources."""
        pass

    @abstractmethod
    def is_connected(self) -> bool:
        """Return whether source is currently active/connected."""
        pass

    @abstractmethod
    async def get_next_packet(self) -> Optional[CsiPacket]:
        """Fetch or generate the next CSI packet."""
        pass

    @abstractmethod
    def get_source_info(self) -> Dict[str, Any]:
        """Return metadata regarding the current source."""
        pass
