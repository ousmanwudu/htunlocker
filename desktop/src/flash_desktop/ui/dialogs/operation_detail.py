from datetime import datetime
from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QTableWidget, QTableWidgetItem,
    QPushButton, QGroupBox, QTextEdit, QMessageBox
)
from PySide6.QtCore import Signal
from flash_desktop.api.client import ApiClient
from flash_desktop.api.endpoints import Endpoints
from flash_desktop.workers.api_worker import run_async
from flash_desktop.workers.sse_worker import SseWorker
from flash_desktop.utils.formatters import format_bytes


class OperationDetailDialog(QDialog):
    operationChanged = Signal(int)

    def __init__(self, client: ApiClient, endpoints: Endpoints,
                 operation_id: int):
        super().__init__()
        self.client = client
        self.endpoints = endpoints
        self.operation_id = operation_id
        self.operation: dict | None = None
        self._sse_worker: SseWorker | None = None

        self.setWindowTitle(f"Operation #{operation_id}")
        self.resize(900, 720)

        layout = QVBoxLayout(self)

        header = QHBoxLayout()
        self.title = QLabel(f"Operation #{operation_id}")
        self.title.setStyleSheet("font-weight: bold; font-size: 14pt;")
        self.status_label = QLabel("…")
        header.addWidget(self.title)
        header.addStretch()
        header.addWidget(self.status_label)
        layout.addLayout(header)

        part_box = QGroupBox("Partitions")
        part_layout = QVBoxLayout(part_box)
        self.part_table = QTableWidget(0, 6)
        self.part_table.setHorizontalHeaderLabels(
            ["Name", "Status", "Progress", "Written", "Total", "Error"])
        self.part_table.horizontalHeader().setStretchLastSection(True)
        self.part_table.setEditTriggers(QTableWidget.NoEditTriggers)
        part_layout.addWidget(self.part_table)
        layout.addWidget(part_box, 2)

        verify_box = QGroupBox("Verification")
        verify_layout = QVBoxLayout(verify_box)
        self.verify_label = QLabel("Loading…")
        self.avb_label = QLabel("Loading…")
        verify_layout.addWidget(self.verify_label)
        verify_layout.addWidget(self.avb_label)
        layout.addWidget(verify_box)

        log_box = QGroupBox("Log")
        log_layout = QVBoxLayout(log_box)
        self.log = QTextEdit()
        self.log.setReadOnly(True)
        self.log.setStyleSheet("font-family: monospace; font-size: 9pt;")
        log_layout.addWidget(self.log)
        layout.addWidget(log_box, 1)

        btns = QHBoxLayout()
        self.resume_btn = QPushButton("Resume")
        self.resume_btn.setEnabled(False)
        self.resume_btn.clicked.connect(self._on_resume)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self._on_cancel)
        self.close_btn = QPushButton("Close")
        self.close_btn.clicked.connect(self.accept)
        btns.addWidget(self.resume_btn)
        btns.addWidget(self.cancel_btn)
        btns.addStretch()
        btns.addWidget(self.close_btn)
        layout.addLayout(btns)

        self._load()

    def _load(self):
        def do():
            op = self.endpoints.get_operation(self.operation_id)
            parts = self.endpoints.get_operation_partitions(self.operation_id)
            fw_id = op.get("firmware_id")
            ver = (self.endpoints.get_firmware_verifications(fw_id)
                   if fw_id else [])
            avb = (self.endpoints.get_firmware_avb(fw_id)
                   if fw_id else [])
            return {"op": op, "parts": parts, "ver": ver, "avb": avb}

        def on_done(result):
            self.operation = result["op"]
            self._render_operation()
            self._render_partitions(result["parts"])
            self._render_verification(result["ver"], result["avb"])
            self._maybe_attach_sse()

        run_async(do, on_done,
                  on_error=lambda m: self._log(f"load failed: {m}"))

    def _render_operation(self):
        status = self.operation.get("status", "?")
        self.status_label.setText(status)
        self.status_label.setStyleSheet(
            f"color: {self._status_color(status)}; font-weight: bold;")
        self.resume_btn.setEnabled(status in ("failed", "timeout"))
        self.cancel_btn.setEnabled(status in ("running", "pending"))

    def _status_color(self, status: str) -> str:
        return {
            "done": "#2e7d32", "failed": "#c62828",
            "timeout": "#ef6c00", "cancelled": "#757575",
            "running": "#1565c0", "pending": "#616161",
        }.get(status, "#000000")

    def _render_partitions(self, parts: list[dict]):
        self.part_table.setRowCount(len(parts))
        for i, p in enumerate(parts):
            total = p.get("total_bytes") or 0
            written = p.get("bytes_written") or 0
            pct = f"{int(100 * written / total)}%" if total > 0 else "-"
            cells = [
                p.get("partition_name", ""),
                p.get("status", ""),
                pct,
                format_bytes(written),
                format_bytes(total) if total else "-",
                p.get("last_error") or "",
            ]
            for c, val in enumerate(cells):
                self.part_table.setItem(i, c, QTableWidgetItem(str(val)))

    def _render_verification(self, ver: list[dict], avb: list[dict]):
        def badge(rows, label):
            if not rows:
                return f"{label}: none recorded", "#757575"
            all_ok = all(r.get("passed") for r in rows)
            parts = [f"{'✓' if r.get('passed') else '✗'} "
                     f"{r.get('check_type', 'check')}" for r in rows]
            return f"{label}: " + " | ".join(parts), (
                "#2e7d32" if all_ok else "#c62828")

        text, color = badge(ver, "Package")
        self.verify_label.setText(text)
        self.verify_label.setStyleSheet(f"color: {color};")

        if not avb:
            self.avb_label.setText("AVB: none recorded")
            self.avb_label.setStyleSheet("color: #757575;")
        else:
            all_ok = all(v.get("passed") for v in avb)
            parts = [
                f"{'✓' if v.get('passed') else '✗'} "
                f"vbmeta({v.get('verified_against', '?')})"
                for v in avb
            ]
            self.avb_label.setText("AVB: " + " | ".join(parts))
            self.avb_label.setStyleSheet(
                f"color: {'#2e7d32' if all_ok else '#c62828'};")

    def _maybe_attach_sse(self):
        if self.operation and self.operation.get("status") in (
                "running", "pending"):
            self._attach_sse()

    def _attach_sse(self):
        if self._sse_worker:
            return
        self._sse_worker = SseWorker(self.client, self.operation_id)
        self._sse_worker.event.connect(self._on_sse_event)
        self._sse_worker.error.connect(
            lambda m: self._log(f"SSE: {m}"))
        self._sse_worker.reconnecting.connect(
            lambda s: self._log(f"SSE reconnect in {s}s"))
        self._sse_worker.start()

    def _on_sse_event(self, ev: dict):
        data = ev.get("data", {})
        if "progress" in data:
            self._log(f"[{data.get('progress')}%] {data.get('step', '')}")
        if "error" in data:
            self._log(f"ERROR: {data['error']}")
        if ev.get("event") == "done":
            self._load()
        else:
            self._load()

    def _log(self, text: str):
        ts = datetime.now().strftime("%H:%M:%S")
        self.log.append(f"[{ts}] {text}")

    def _on_resume(self):
        if QMessageBox.question(
            self, "Resume",
            "Resume from the last completed partition?",
            QMessageBox.Yes | QMessageBox.No,
        ) != QMessageBox.Yes:
            return
        try:
            self.endpoints.resume_operation(self.operation_id)
            self._log("resume requested")
            self._load()
        except Exception as e:
            QMessageBox.critical(self, "Resume failed", str(e))

    def _on_cancel(self):
        try:
            self.endpoints.cancel_operation(self.operation_id)
            self._log("cancel requested")
            self._load()
        except Exception as e:
            QMessageBox.critical(self, "Cancel failed", str(e))

    def closeEvent(self, event):
        if self._sse_worker:
            self._sse_worker.stop()
            self._sse_worker.wait(1500)
        super().closeEvent(event)
