"""Firmwares tab: list firmware images and register new ones via package upload."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QFileDialog,
    QComboBox, QFormLayout, QLineEdit, QMessageBox,
    QDialog, QDialogButtonBox
)
from PySide6.QtCore import Qt
from flash_desktop.api.client import ApiClient
from flash_desktop.api.endpoints import Endpoints
from flash_desktop.workers.api_worker import run_async


class UploadFirmwareDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Register Firmware")
        self.setMinimumWidth(500)
        form = QFormLayout(self)

        self.name = QLineEdit()
        self.chipset = QLineEdit()
        self.chipset.setPlaceholderText("MT6781")
        self.android = QLineEdit()
        self.package_type = QComboBox()
        self.package_type.addItems(["mtk_zip", "unisoc_pac"])
        self.package_path = QLineEdit()
        self.package_btn = QPushButton("Browse…")
        self.package_btn.clicked.connect(self._browse)
        pkg_row = QHBoxLayout()
        pkg_row.addWidget(self.package_path, 1)
        pkg_row.addWidget(self.package_btn)

        form.addRow("Name", self.name)
        form.addRow("Chipset", self.chipset)
        form.addRow("Android", self.android)
        form.addRow("Package type", self.package_type)
        form.addRow("Package", pkg_row)

        btns = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        form.addRow(btns)

    def _browse(self):
        path, _ = QFileDialog.getOpenFileName(
            self, "Select package", "",
            "Firmware packages (*.zip *.pac);;All files (*)")
        if path:
            self.package_path.setText(path)

    def data(self) -> dict:
        return {
            "name": self.name.text().strip(),
            "chipset": self.chipset.text().strip(),
            "android_version": self.android.text().strip() or None,
            "package_type": self.package_type.currentText(),
            "package_path": self.package_path.text().strip(),
        }


class FirmwaresTab(QWidget):
    def __init__(self, client: ApiClient, endpoints: Endpoints):
        super().__init__()
        self.client = client
        self.endpoints = endpoints

        layout = QVBoxLayout(self)
        top = QHBoxLayout()
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.load)
        self.upload_btn = QPushButton("Register firmware…")
        self.upload_btn.clicked.connect(self._on_upload)
        top.addWidget(self.refresh_btn)
        top.addWidget(self.upload_btn)
        top.addStretch()
        layout.addLayout(top)

        self.table = QTableWidget(0, 5)
        self.table.setHorizontalHeaderLabels(
            ["ID", "Name", "Chipset", "Android", "Storage"])
        self.table.horizontalHeader().setStretchLastSection(True)
        layout.addWidget(self.table, 1)

    def load(self):
        def do():
            return self.endpoints.list_firmwares()

        def on_done(items):
            self.table.setRowCount(len(items))
            for i, f in enumerate(items):
                self.table.setItem(i, 0, QTableWidgetItem(str(f.get("id"))))
                self.table.setItem(i, 1, QTableWidgetItem(f.get("name", "")))
                self.table.setItem(i, 2, QTableWidgetItem(f.get("chipset", "")))
                self.table.setItem(i, 3,
                    QTableWidgetItem(f.get("android_version") or ""))
                self.table.setItem(i, 4,
                    QTableWidgetItem(f.get("storage") or ""))

        run_async(do, on_done,
                  on_error=lambda m: QMessageBox.warning(self, "Error", m))

    def _on_upload(self):
        dlg = UploadFirmwareDialog(self)
        if dlg.exec() != QDialog.Accepted:
            return
        data = dlg.data()
        if not data["name"] or not data["chipset"] or not data["package_path"]:
            QMessageBox.warning(self, "Missing fields",
                                "Name, chipset and package are required.")
            return

        def do():
            # Upload package via multipart form
            with open(data["package_path"], "rb") as f:
                files = {"package": (data["package_path"].split("/")[-1], f,
                                     "application/octet-stream")}
                form = {
                    "chipset": data["chipset"],
                    "name": data["name"],
                    "package_type": data["package_type"],
                }
                r = self.client.post("/firmwares/ingest-package",
                                     data=form, files=files)
                r.raise_for_status()
                return r.json()

        def on_done(resp):
            QMessageBox.information(self, "Registered",
                                    f"Firmware #{resp['firmware_id']} created")
            self.load()

        run_async(do, on_done,
                  on_error=lambda m: QMessageBox.critical(self, "Upload failed", m))