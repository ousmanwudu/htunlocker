"""Read selected device partitions through the shared flash engine."""

from __future__ import annotations

import re
import threading
from datetime import datetime
from pathlib import Path
from typing import Any, Callable

from PySide6.QtCore import QThread, Signal


class ReadWorker(QThread):
    progress = Signal(int, str)
    finished = Signal(bool, str, list)

    def __init__(self, engine_factory: Callable[[Any], Any], firmware_row: Any,
                 partitions: list[str], output_dir: str):
        super().__init__()
        self.engine_factory = engine_factory
        self.firmware_row = firmware_row
        self.partitions = partitions
        self.output_dir = output_dir
        self._cancel = threading.Event()

    def cancel(self):
        self._cancel.set()

    def run(self):
        engine = None
        saved: list[str] = []
        try:
            stamp = datetime.now().strftime("%Y%m%d-%H%M%S")
            output_dir = Path(self.output_dir) / f"backup-{stamp}"
            output_dir.mkdir(parents=True, exist_ok=False)
            self.progress.emit(2, "creating engine")
            engine = self.engine_factory(self.firmware_row)
            self.progress.emit(5, "connecting")
            if not engine.connect():
                raise RuntimeError("The engine could not connect to the device.")

            device_parts = {part.name: part for part in engine.list_partitions()}
            missing = [name for name in self.partitions if name not in device_parts]
            if missing:
                raise RuntimeError(
                    "These selected partitions are not present on the device: "
                    + ", ".join(missing[:6]))

            total = max(1, len(self.partitions))
            for index, name in enumerate(self.partitions):
                if self._cancel.is_set():
                    raise InterruptedError("Read cancelled after the current partition.")
                safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", name).strip("._")
                if not safe_name:
                    raise ValueError(f"Invalid partition name: {name!r}")
                destination = output_dir / f"{safe_name}.img"
                self.progress.emit(int(index * 100 / total), f"read:{name}")
                if not engine.read_partition(name, str(destination)):
                    raise RuntimeError(f"The engine could not read partition {name}.")
                saved.append(str(destination))
            self.progress.emit(100, "read complete")
            self.finished.emit(True, "ok", saved)
        except Exception as error:
            self.finished.emit(False, str(error), saved)
        finally:
            if engine:
                close = getattr(engine, "close", None)
                if close:
                    try:
                        close()
                    except Exception:
                        pass
