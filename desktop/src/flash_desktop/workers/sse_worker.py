from PySide6.QtCore import QThread, Signal
from flash_desktop.api.client import ApiClient
from flash_desktop.api.sse import stream_operation


class SseWorker(QThread):
    event = Signal(dict)
    finished = Signal()
    error = Signal(str)
    reconnecting = Signal(int)

    def __init__(self, client: ApiClient, op_id: int,
                 max_retries: int = 5):
        super().__init__()
        self.client = client
        self.op_id = op_id
        self.max_retries = max_retries
        self._stop = False
        self._last_event_id: str | None = None

    def stop(self):
        self._stop = True

    def run(self):
        attempt = 0
        while not self._stop and attempt <= self.max_retries:
            try:
                for ev in stream_operation(
                        self.client, self.op_id,
                        last_event_id=self._last_event_id):
                    if self._stop:
                        return
                    if "id" in ev:
                        self._last_event_id = ev["id"]
                    self.event.emit(ev)
                    if ev.get("event") in {"done", "failed", "cancelled"}:
                        self.finished.emit()
                        return
                self.finished.emit()
                return
            except Exception as e:
                self.error.emit(str(e))
                attempt += 1
                if attempt > self.max_retries or self._stop:
                    break
                backoff = min(2 ** attempt, 30)
                self.reconnecting.emit(backoff)
                for _ in range(backoff):
                    if self._stop:
                        return
                    self.msleep(1000)
        self.finished.emit()
