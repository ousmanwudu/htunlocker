"""Devices tab: scan USB devices (local + server-known)."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QTableWidget, QTableWidgetItem, QPushButton
)
from flash_desktop.api.client import ApiClient
from flash_desktop.api.endpoints import Endpoints
from flash_desktop.workers.usb_worker import UsbScanWorker
from flash_desktop.workers.api_worker import run_async


class DevicesTab(QWidget):
    def __init__(self, client: ApiClient, endpoints: Endpoints):
        super().__init__()
        self.client = client
        self.endpoints = endpoints

        layout = QVBoxLayout(self)
        self.local_btn = QPushButton("Scan local USB")
        self.local_btn.clicked.connect(self._scan_local)
        self.remote_btn = QPushButton("List server-known devices")
        self.remote_btn.clicked.connect(self._scan_remote)
        layout.addWidget(self.local_btn)
        layout.addWidget(self.remote_btn)

        self.table = QTableWidget(0, 4)
        self.table.setHorizontalHeaderLabels(["Source", "Family", "Mode", "Info"])
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table, 1)

    def _scan_local(self):
        self.table.setRowCount(0)
        worker = UsbScanWorker()

        def on_devs(devs):
            for d in devs:
                self._append("local", d["family"], d["mode"],
                             f"VID={d['vid']:04x} PID={d['pid']:04x}")

        worker.devices.connect(on_devs)
        worker.error.connect(
            lambda m: self._append("local", "error", "-", m))
        worker.start()
        self._usb_worker = worker

    def _scan_remote(self):
        self.table.setRowCount(0)
        run_async(self.endpoints.scan_devices,
                  on_done=lambda devs: [self._append(
                      "server", d["family"], d["mode"],
                      f"VID={d['vid']} PID={d['pid']}") for d in devs],
                  on_error=lambda m: self._append("server", "error", "-", m))

    def _append(self, source, family, mode, info):
        row = self.table.rowCount()
        self.table.insertRow(row)
        self.table.setItem(row, 0, QTableWidgetItem(source))
        self.table.setItem(row, 1, QTableWidgetItem(family))
        self.table.setItem(row, 2, QTableWidgetItem(mode))
        self.table.setItem(row, 3, QTableWidgetItem(info))