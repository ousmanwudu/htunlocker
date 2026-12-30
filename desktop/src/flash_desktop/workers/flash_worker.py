"""Flash worker: runs the flash engine in a background QThread with cooperative cancellation."""

from __future__ import annotations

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
                 resume_plan: dict[str, int] | None = None):
        super().__init__()
        self.engine_factory = engine_factory
        self.firmware_row = firmware_row
        self.partitions = partitions
        self.resume_plan = resume_plan or {}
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

            self._check_cancel()
            self.progress.emit(5, "connecting")
            if not engine.connect():
                raise RuntimeError("engine.connect() failed")

            self._check_cancel()
            self.progress.emit(15, "reading partition table")
            _ = engine.list_partitions()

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
