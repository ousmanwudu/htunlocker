"""Operations tab: list flash operations."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem, QPushButton,
    QMessageBox,
)
from flash_desktop.api.client import ApiClient
from flash_desktop.api.endpoints import Endpoints
from flash_desktop.workers.api_worker import run_async
from flash_desktop.ui.dialogs.operation_detail import OperationDetailDialog


class OperationsTab(QWidget):
    def __init__(self, client: ApiClient, endpoints: Endpoints):
        super().__init__()
        self.client = client
        self.endpoints = endpoints

        layout = QVBoxLayout(self)
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.load)
        layout.addWidget(self.refresh_btn)

        self.table = QTableWidget(0, 7)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Time", "Engine", "Mode", "Partition", "Status", "Error"])
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(QTableWidget.NoEditTriggers)
        self.table.cellDoubleClicked.connect(self._open_operation)
        layout.addWidget(self.table, 1)

    def load(self):
        run_async(self.endpoints.list_operations,
                  on_done=self._render,
                  on_error=lambda m: QMessageBox.warning(
                      self, "Could not load operations", m))

    def _open_operation(self, row: int, _column: int):
        item = self.table.item(row, 0)
        if not item:
            return
        try:
            operation_id = int(item.text())
        except ValueError:
            return
        dialog = OperationDetailDialog(
            self.client, self.endpoints, operation_id)
        dialog.exec()

    def _render(self, ops: list[dict]):
        self.table.setRowCount(len(ops))
        for i, op in enumerate(ops):
            cells = [
                str(op.get("id", "")),
                op.get("created_at", "")[:19],
                op.get("engine", ""),
                op.get("mode", ""),
                op.get("partition", ""),
                op.get("status", ""),
                op.get("error_message") or "",
            ]
            for c, val in enumerate(cells):
                self.table.setItem(i, c, QTableWidgetItem(str(val)))
