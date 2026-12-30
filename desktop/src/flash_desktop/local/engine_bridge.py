"""Engine bridge for calling flash engines directly from the desktop client.

Provides a synchronous bridge between the Qt UI and the shared ``engines``
package when running in local (offline) flashing mode.
"""

from __future__ import annotations

from types import SimpleNamespace
from typing import Any

from engines.factory import create_engine


class EngineBridge:
    """Wrapper around engines.factory.create_engine for local flashing."""

    def __init__(self, fw_row: SimpleNamespace):
        self.engine = create_engine(fw_row)
        self._connected = False

    def connect(self) -> bool:
        self._connected = self.engine.connect()
        return self._connected

    def list_partitions(self) -> list[dict[str, Any]]:
        if not self._connected:
            raise RuntimeError("engine not connected")
        return self.engine.list_partitions()

    def write_partition(self, partition: str, image_path: str) -> bool:
        if not self._connected:
            raise RuntimeError("engine not connected")
        return self.engine.write_partition(partition, image_path)

    def reboot(self) -> None:
        if not self._connected:
            raise RuntimeError("engine not connected")
        self.engine.reboot()

    def close(self) -> None:
        try:
            self.engine.close()
        except Exception:
            pass
        self._connected = False
