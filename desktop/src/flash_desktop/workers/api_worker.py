from PySide6.QtCore import QObject, QRunnable, QThreadPool, Signal
from typing import Callable, Any


class _WorkerSignals(QObject):
    finished = Signal(object)
    error = Signal(str)


class ApiWorker(QRunnable):
    """Run any callable in QThreadPool; emits result/error via signals."""
    def __init__(self, fn: Callable[[], Any]):
        super().__init__()
        self.fn = fn
        self.signals = _WorkerSignals()

    def run(self):
        try:
            result = self.fn()
            self.signals.finished.emit(result)
        except Exception as e:
            self.signals.error.emit(str(e))


def run_async(fn: Callable[[], Any],
              on_done: Callable[[Any], None],
              on_error: Callable[[str], None] | None = None):
    """Convenience wrapper: run fn in global pool, invoke callbacks."""
    worker = ApiWorker(fn)
    worker.signals.finished.connect(on_done)
    if on_error:
        worker.signals.error.connect(on_error)
    else:
        worker.signals.error.connect(
            lambda msg: print(f"[ApiWorker] error: {msg}"))
    QThreadPool.globalInstance().start(worker)