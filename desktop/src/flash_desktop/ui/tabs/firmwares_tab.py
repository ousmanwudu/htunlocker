"""Firmwares tab: list firmware images and register new ones via package upload."""

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPushButton,
    QTableWidget, QTableWidgetItem, QFileDialog,
    QComboBox, QFormLayout, QLineEdit, QMessageBox, QLabel,
    QDialog, QDialogButtonBox
)
from PySide6.QtCore import Qt
from flash_desktop.api.client import ApiClient
from flash_desktop.api.endpoints import Endpoints
from flash_desktop.workers.api_worker import run_async


class UploadFirmwareDialog(QDialog):
    def __init__(self, chipsets: list[dict], parent=None):
        super().__init__(parent)
        self.setWindowTitle("Register Firmware")
        self.setMinimumWidth(500)
        form = QFormLayout(self)

        self.name = QLineEdit()
        self.chipset = QComboBox()
        self._chipsets = {}
        for chipset in chipsets:
            family = chipset.get("family")
            if family not in {"MTK", "SPD"}:
                continue
            self._chipsets[chipset["id"]] = chipset
            self.chipset.addItem(
                f"{chipset['name']} · {family}", chipset["id"])
        self.android = QLineEdit()
        self.package_format = QLabel("MTK ZIP" if self.chipset.count() else "Unavailable")
        self.chipset.currentIndexChanged.connect(self._update_package_format)
        self.package_path = QLineEdit()
        self.package_btn = QPushButton("Browse…")
        self.package_btn.clicked.connect(self._browse)
        pkg_row = QHBoxLayout()
        pkg_row.addWidget(self.package_path, 1)
        pkg_row.addWidget(self.package_btn)

        form.addRow("Name", self.name)
        form.addRow("Chipset", self.chipset)
        form.addRow("Android", self.android)
        form.addRow("Package format", self.package_format)
        form.addRow("Package", pkg_row)
        note = QLabel(
            "Package upload supports MTK ZIP and Unisoc PAC. "
            "Qualcomm package registration is not available in this dialog.")
        note.setWordWrap(True)
        note.setObjectName("mutedLabel")
        form.addRow(note)

        btns = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.button(QDialogButtonBox.Ok).setEnabled(self.chipset.count() > 0)
        btns.accepted.connect(self.accept)
        btns.rejected.connect(self.reject)
        form.addRow(btns)

    def _browse(self):
        family = self._selected_chipset().get("family") if self.chipset.count() else None
        file_filter = (
            "MTK firmware packages (*.zip);;All files (*)"
            if family == "MTK" else
            "Unisoc firmware packages (*.pac);;All files (*)"
        )
        path, _ = QFileDialog.getOpenFileName(
            self, "Select package", "", file_filter)
        if path:
            self.package_path.setText(path)

    def _selected_chipset(self) -> dict:
        return self._chipsets.get(self.chipset.currentData(), {})

    def _update_package_format(self, _index):
        family = self._selected_chipset().get("family")
        self.package_format.setText(
            "MTK ZIP" if family == "MTK" else "Unisoc PAC")

    def data(self) -> dict:
        chipset = self._selected_chipset()
        return {
            "name": self.name.text().strip(),
            "chipset_id": self.chipset.currentData(),
            "family": chipset.get("family"),
            "android_version": self.android.text().strip() or None,
            "package_type": "mtk_zip" if chipset.get("family") == "MTK" else "unisoc_pac",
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
        run_async(
            self.endpoints.list_chipsets,
            on_done=self._show_upload_dialog,
            on_error=lambda message: QMessageBox.warning(
                self, "Could not load chipsets", message),
        )

    def _show_upload_dialog(self, chipsets: list[dict]):
        dlg = UploadFirmwareDialog(chipsets, self)
        if dlg.exec() != QDialog.Accepted:
            return
        data = dlg.data()
        if not data["name"] or data["chipset_id"] is None or not data["package_path"]:
            QMessageBox.warning(self, "Missing fields",
                                "Name, chipset and package are required.")
            return

        def do():
            with open(data["package_path"], "rb") as f:
                return self.endpoints.ingest_package(
                    f,
                    data["chipset_id"],
                    data["name"],
                    data["package_type"],
                    data["android_version"],
                )

        def on_done(resp):
            QMessageBox.information(self, "Registered",
                                    f"Firmware #{resp['firmware_id']} created")
            self.load()

        run_async(do, on_done,
                  on_error=lambda m: QMessageBox.critical(self, "Upload failed", m))
