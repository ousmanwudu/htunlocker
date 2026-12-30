"""Flash worker: runs the flash engine in a background QThread with cooperative cancellation."""

from __future__ import annotations

import os
from typing import Any, Callable

from PySide6.QtCore import QThread, Signal

from flash_desktop.state.cancel_token import CancelToken


class FlashCancelled(Exception):
    pass


class FlashWorker(QThread):
    """
    Cooperative cancellation replaces the previous terminate() call.
    The engine is expected to check `token.is_set()` internally at
    safe points; this worker also checks between partitions.
    """
    progress = Signal(int, str)          # percent, step
    finished = Signal(bool, str, dict)   # ok, message, result
    cancelled = Signal(str)              # reason

    def __init__(self, engine_factory: Callable[[Any], Any],
                 firmware_row: Any,
                 partitions: list[dict],
                 resume_plan: dict[str, int] | None = None,
                 pac_path: str | None = None):
        super().__init__()
        self.engine_factory = engine_factory
        self.firmware_row = firmware_row
        self.partitions = partitions
        self.resume_plan = resume_plan or {}
        self.pac_path = pac_path
        self.token = CancelToken()

    def cancel(self, reason: str = "user cancelled"):
        self.token.set(reason)

    def _check_cancel(self):
        if self.token.is_set():
            raise FlashCancelled(self.token.reason or "cancelled")

    def run(self):
        engine = None
        try:
            self._check_cancel()
            self.progress.emit(2, "creating engine")
            engine = self.engine_factory(self.firmware_row)

            if self.pac_path:
                if not os.path.isfile(self.pac_path):
                    raise FileNotFoundError(self.pac_path)
                flash_pac = getattr(engine, "flash_pac", None)
                if not callable(flash_pac):
                    raise RuntimeError("The selected engine does not support PAC flashing.")
                self.progress.emit(15, "flashing full PAC package")
                if not flash_pac(self.pac_path):
                    raise RuntimeError("The engine could not flash the PAC package.")
                self.progress.emit(100, "done")
                self.finished.emit(True, "ok", {"written": 1, "pac": True})
                return

            self._check_cancel()
            self.progress.emit(5, "connecting")
            if not engine.connect():
                raise RuntimeError("engine.connect() failed")

            self._check_cancel()
            self.progress.emit(15, "reading partition table")
            device_partitions = engine.list_partitions()
            device_by_name = {part.name: part for part in device_partitions}
            missing = [
                part["name"] for part in self.partitions
                if part["name"] not in device_by_name
            ]
            if missing:
                preview = ", ".join(missing[:6])
                suffix = " …" if len(missing) > 6 else ""
                raise RuntimeError(
                    "Selected firmware partitions are not present on the device: "
                    f"{preview}{suffix}. Check the model and firmware package."
                )

            for part in self.partitions:
                image_path = part["image_path"]
                if not os.path.isfile(image_path):
                    raise FileNotFoundError(image_path)
                image_size = os.path.getsize(image_path)
                device_size = device_by_name[part["name"]].size
                if device_size > 0 and image_size > device_size:
                    raise RuntimeError(
                        f"{part['name']} image ({image_size} bytes) is larger "
                        f"than the device partition ({device_size} bytes)."
                    )

            total = max(1, len(self.partitions))
            written = 0
            for idx, p in enumerate(self.partitions):
                self._check_cancel()
                name = p["name"]
                img = p["image_path"]
                resume_offset = int(self.resume_plan.get(name, 0))
                pct = int(15 + (75 * idx / total))
                self.progress.emit(pct, f"write:{name}")
                ok = engine.write_partition(
                    name, img, resume_offset=resume_offset)
                if not ok:
                    raise RuntimeError(f"write {name} failed")
                written += 1

            self._check_cancel()
            self.progress.emit(95, "reboot")
            engine.reboot()
            self.progress.emit(100, "done")
            self.finished.emit(True, "ok", {"written": written})
        except FlashCancelled as c:
            if engine:
                try:
                    engine.reboot()
                except Exception:
                    pass
            self.cancelled.emit(str(c))
        except Exception as e:
            self.finished.emit(False, str(e), {})
        finally:
            if engine:
                try:
                    engine.close()
                except Exception:
                    pass
