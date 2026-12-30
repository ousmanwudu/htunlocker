"""Upload worker for large firmware file uploads."""

from __future__ import annotations

from PySide6.QtCore import QThread, Signal


class UploadWorker(QThread):
    progress = Signal(int)   # bytes uploaded
    finished = Signal(dict)  # server response
    error = Signal(str)

    def __init__(self, client, upload_file, kind: str = "image"):
        super().__init__()
        self.client = client
        self.upload_file = upload_file
        self.kind = kind

    def run(self):
        try:
            result = self.client.upload_file(self.upload_file, kind=self.kind)
            self.finished.emit(result)
        except Exception as e:  # noqa: BLE001
            self.error.emit(str(e))
