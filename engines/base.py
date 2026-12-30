from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import Optional

@dataclass
class PartitionInfo:
    name: str
    address: int
    size: int
    image_path: Optional[str] = None

class FlashEngine(ABC):
    """Common interface for MTK / SPD / QCOM engines."""

    @abstractmethod
    def connect(self) -> bool:
        """Establish connection in the chip's low-level mode."""
        ...

    @abstractmethod
    def list_partitions(self) -> list[PartitionInfo]:
        """Return partition table (GPT for MTK, PAC layout for SPD, XML for QCOM)."""
        ...

    @abstractmethod
    def read_partition(self, name: str, out_path: str) -> bool:
        ...

    @abstractmethod
    def write_partition(
        self, name: str, image_path: str, resume_offset: int = 0
    ) -> bool:
        ...

    @abstractmethod
    def reboot(self) -> bool:
        ...

