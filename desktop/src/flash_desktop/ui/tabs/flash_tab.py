"""Flash tab: download firmware package, scan USB, select partitions, and flash locally."""

import os, re, shutil, tempfile
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QPushButton,
    QLabel, QFileDialog, QListWidget, QListWidgetItem, QMessageBox,
    QGroupBox, QCheckBox
)
from PySide6.QtCore import Qt, Signal
from flash_desktop.api.client import ApiClient
from flash_desktop.api.endpoints import Endpoints
from flash_desktop.workers.api_worker import run_async
from flash_desktop.workers.flash_worker import FlashWorker
from flash_desktop.workers.sse_worker import SseWorker
from flash_desktop.workers.usb_worker import UsbScanWorker
from flash_desktop.ui.widgets.progress_card import ProgressCard


class FlashTab(QWidget):
    """
    Hybrid client flow:
      1. Pick firmware from server
      2. Download scatter + DA + partition images to temp
      3. Run engine locally via FlashWorker
      4. Report result to server for audit (optional)
    """
    def __init__(self, client: ApiClient, endpoints: Endpoints):
        super().__init__()
        self.client = client
        self.endpoints = endpoints
        self.firmware_list: list[dict] = []
        self.selected_firmware: dict | None = None
        self.partition_images: dict[str, str] = {}
        self._package_dir: str | None = None
        self._selected_partitions: list[str] = []
        self._firmware_details: dict = {}

        layout = QVBoxLayout(self)

        # --- Firmware selector ---
        fw_box = QGroupBox("1. Firmware")
        fw_layout = QHBoxLayout(fw_box)
        self.fw_combo = QComboBox()
        self.fw_combo.currentIndexChanged.connect(self._on_firmware_changed)
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.load_firmwares)
        self.download_btn = QPushButton("Download package")
        self.download_btn.clicked.connect(self._on_download_package)
        self.download_btn.setEnabled(False)
        fw_layout.addWidget(self.fw_combo, 1)
        fw_layout.addWidget(self.refresh_btn)
        fw_layout.addWidget(self.download_btn)
        layout.addWidget(fw_box)

        # --- Device ---
        dev_box = QGroupBox("2. Device")
        dev_layout = QHBoxLayout(dev_box)
        self.device_label = QLabel("Not connected")
        self.scan_btn = QPushButton("Scan USB")
        self.scan_btn.clicked.connect(self._on_scan)
        dev_layout.addWidget(self.device_label, 1)
        dev_layout.addWidget(self.scan_btn)
        layout.addWidget(dev_box)

        # --- Partitions ---
        part_box = QGroupBox("3. Partitions")
        part_layout = QVBoxLayout(part_box)
        self.part_list = QListWidget()
        self.part_list.setSelectionMode(QListWidget.MultiSelection)
        self.all_check = QCheckBox("Select all partitions (dangerous)")
        self.all_check.stateChanged.connect(self._on_all_check)
        part_layout.addWidget(self.part_list)
        part_layout.addWidget(self.all_check)
        layout.addWidget(part_box, 1)

        # --- Progress ---
        prog_box = QGroupBox("4. Progress")
        prog_layout = QVBoxLayout(prog_box)
        self.progress_card = ProgressCard()
        self.flash_btn = QPushButton("Flash selected partitions")
        self.flash_btn.setEnabled(False)
        self.flash_btn.clicked.connect(self._on_flash)
        self.cancel_btn = QPushButton("Cancel")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self._on_cancel)
        prog_layout.addWidget(self.progress_card)
        btns = QHBoxLayout()
        btns.addWidget(self.flash_btn)
        btns.addWidget(self.cancel_btn)
        prog_layout.addLayout(btns)
        layout.addWidget(prog_box)

        self._flash_worker: FlashWorker | None = None
        self._sse_worker: SseWorker | None = None

    # ---- firmware loading ----
    def load_firmwares(self):
        self.fw_combo.clear()
        self.firmware_list = []

        def do():
            return self.endpoints.list_firmwares()

        def on_done(items):
            self.firmware_list = items
            for f in items:
                self.fw_combo.addItem(
                    f"{f.get('name')} ({f.get('chipset','?')})", f.get("id"))

        run_async(do, on_done,
                  on_error=lambda m: QMessageBox.warning(self, "Error", m))

    def _on_firmware_changed(self, _idx):
        fid = self.fw_combo.currentData()
        if fid is None:
            self.download_btn.setEnabled(False)
            return
        self.download_btn.setEnabled(True)
        self.selected_firmware = next(
            (f for f in self.firmware_list if f.get("id") == fid), None)
        self.part_list.clear()
        self.partition_images.clear()
        self._cleanup_package_dir()
        self.all_check.setChecked(False)
        self.flash_btn.setEnabled(False)

    # ---- download package ----
    def _on_download_package(self):
        fw = self.selected_firmware
        if not fw:
            return
        self.download_btn.setEnabled(False)
        self.progress_card.set_title(f"Downloading {fw['name']}")

        def do():
            details = self.endpoints.get_firmware(fw["id"])
            tmpdir = Path(tempfile.mkdtemp(prefix="flash_desktop_"))
            images: dict[str, str] = {}
            downloaded: dict[str, str] = {}
            try:
                mtk = details.get("mtk_details") or {}
                spd = details.get("spd_details") or {}
                qcom = details.get("qcom_details") or {}
                for field, kind in [
                    ("scatter_file_id", "scatter"),
                    ("da_file_id", "da"),
                    ("preloader_file_id", "preloader"),
                ]:
                    file_id = mtk.get(field) or details.get(field)
                    if file_id:
                        url = mtk.get(f"{field.removesuffix('_file_id')}_url") or details.get(
                            f"{field.removesuffix('_file_id')}_url")
                        images[kind] = self._download_firmware_file(
                            file_id, url, kind, tmpdir, downloaded)

                for field, kind in [
                    ("fdl1_file_id", "fdl1"), ("fdl2_file_id", "fdl2"),
                    ("pac_file_id", "pac"), ("programmer_file_id", "programmer"),
                    ("rawprogram_file_id", "rawprogram"), ("patch_file_id", "patch"),
                ]:
                    detail = spd if field.startswith(("fdl", "pac")) else qcom
                    file_id = detail.get(field) or details.get(field)
                    if file_id:
                        url = detail.get(f"{field.removesuffix('_file_id')}_url")
                        images[kind] = self._download_firmware_file(
                            file_id, url, kind, tmpdir, downloaded)

                for entry in details.get("partitions", []):
                    pname = str(entry.get("name", "")).strip()
                    if not pname or not entry.get("url"):
                        continue
                    safe_name = re.sub(r"[^A-Za-z0-9_.-]+", "_", pname).strip("._")
                    if not safe_name:
                        continue
                    key = entry.get("file_id") or entry["url"]
                    if key not in downloaded:
                        dest = tmpdir / f"{safe_name}.img"
                        self._stream_download(entry["url"], dest)
                        downloaded[key] = str(dest)
                    images[pname] = downloaded[key]
                return {"tmpdir": str(tmpdir), "images": images,
                        "details": details}
            except Exception:
                shutil.rmtree(tmpdir, ignore_errors=True)
                raise

        def on_done(result):
            old_dir = self._package_dir
            self._package_dir = result["tmpdir"]
            if old_dir and old_dir != self._package_dir:
                shutil.rmtree(old_dir, ignore_errors=True)
            self.partition_images = result["images"]
            self._firmware_details = result["details"]
            self.progress_card.set_title("Package ready")
            self.part_list.clear()
            support_files = {
                "scatter", "da", "preloader", "fdl1", "fdl2", "pac",
                "programmer", "rawprogram", "patch",
            }
            partition_names = list(self._firmware_details.get("partitions", []))
            if partition_names and isinstance(partition_names[0], dict):
                partition_names = [entry.get("name") for entry in partition_names]
            if not partition_names:
                partition_names = [
                    name for name in self.partition_images
                    if name not in support_files
                ]
            for pname in dict.fromkeys(name for name in partition_names if name in self.partition_images):
                self.part_list.addItem(pname)
            self.flash_btn.setEnabled(self.part_list.count() > 0)
            self.download_btn.setEnabled(True)

        def on_err(msg: str):
            self.download_btn.setEnabled(True)
            QMessageBox.critical(self, "Download failed", msg)

        run_async(do, on_done, on_err)

    def _download_firmware_file(self, file_id, url, name, tmpdir, downloaded):
        file_info = None
        if not url:
            file_info = self.endpoints.get_file(str(file_id))
            url = file_info.get("download_url") or file_info.get("url")
        if not url:
            raise RuntimeError(f"No download URL is available for {name}.")
        key = str(file_id)
        if key not in downloaded:
            filename = Path(file_info.get("filename", "")).name if file_info else ""
            suffix = Path(filename).suffix or ".bin"
            dest = tmpdir / f"{name}{suffix}"
            self._stream_download(url, dest)
            downloaded[key] = str(dest)
        return downloaded[key]

    def _stream_download(self, url, dest: Path):
        with self.client._http.stream("GET", url) as response:
            response.raise_for_status()
            with dest.open("wb") as output:
                for chunk in response.iter_bytes(1024 * 1024):
                    output.write(chunk)

    def _cleanup_package_dir(self):
        if self._package_dir:
            shutil.rmtree(self._package_dir, ignore_errors=True)
            self._package_dir = None

    # ---- USB scan ----
    def _on_scan(self):
        self.device_label.setText("Scanning…")
        worker = UsbScanWorker()

        def on_devices(devs):
            if not devs:
                self.device_label.setText("No supported device found")
                return
            lines = [f"{d['family']} / {d['mode']}" for d in devs]
            self.device_label.setText(" | ".join(lines))

        worker.devices.connect(on_devices)
        worker.error.connect(
            lambda m: self.device_label.setText(f"Scan error: {m}"))
        worker.start()
        self._usb_worker = worker

    # ---- select all ----
    def _on_all_check(self, state):
        if state == Qt.Checked:
            self.part_list.selectAll()
        else:
            self.part_list.clearSelection()

    # ---- flash ----
    def _on_flash(self):
        if not self.selected_firmware:
            return
        selected = [it.text() for it in self.part_list.selectedItems()]
        if not selected:
            QMessageBox.information(self, "No partitions",
                                    "Select at least one partition.")
            return
        if self.all_check.isChecked():
            r = QMessageBox.warning(
                self, "Confirm",
                "You selected ALL partitions. This may brick the device. "
                "Continue?",
                QMessageBox.Yes | QMessageBox.No)
            if r != QMessageBox.Yes:
                return

        # Build engine input row (minimal — depends on your engines package)
        fw_details = self._firmware_details
        mtk_details = fw_details.get("mtk_details") or {}
        spd_details = fw_details.get("spd_details") or {}
        qcom_details = fw_details.get("qcom_details") or {}
        from types import SimpleNamespace
        fw_row = SimpleNamespace(
            chipset=fw_details["chipset"],
            scatter_path=self.partition_images.get("scatter"),
            da_path=self.partition_images.get("da"),
            fdl1_path=self.partition_images.get("fdl1"),
            fdl1_addr=spd_details.get("fdl1_addr"),
            fdl2_path=self.partition_images.get("fdl2"),
            fdl2_addr=spd_details.get("fdl2_addr"),
            pac_path=self.partition_images.get("pac"),
            programmer_path=self.partition_images.get("programmer"),
            rawprogram_xml=self.partition_images.get("rawprogram"),
            patch_xml=self.partition_images.get("patch"),
            storage_type=qcom_details.get("storage", fw_details.get("storage")),
            is_v6=mtk_details.get("is_v6", False),
        )

        # Import engine factory lazily (from shared engines package)
        try:
            from engines.factory import create_engine
        except Exception as e:
            QMessageBox.critical(self, "Engine not available", str(e))
            return

        parts = [{"name": n, "image_path": self.partition_images[n]}
                 for n in selected]
        self._selected_partitions = selected

        self._flash_worker = FlashWorker(create_engine, fw_row, parts)
        self._flash_worker.progress.connect(self.progress_card.set_progress)
        self._flash_worker.finished.connect(self._on_flash_done)
        self._flash_worker.cancelled.connect(self._on_flash_cancelled)
        self.flash_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.progress_card.set_title("Flashing…")
        self._flash_worker.start()

    def _on_flash_done(self, ok: bool, message: str, result: dict):
        self.flash_btn.setEnabled(True)
        self.cancel_btn.setEnabled(False)
        if ok:
            self.progress_card.set_title("Done")
            self.progress_card.set_progress(100, "complete")
            QMessageBox.information(self, "Success", "Flash completed.")
        else:
            self.progress_card.set_title("Failed")
            QMessageBox.critical(self, "Flash failed", message)

        # Report to server for audit (best-effort)
        try:
            self.endpoints.report_local_operation({
                "firmware_id": self.selected_firmware["id"],
                "engine": self.selected_firmware["chipset"][:3].lower(),
                "mode": "write",
                "partition": ",".join(self._selected_partitions[:20]),
                "status": "done" if ok else "failed",
                "error_message": None if ok else message,
            })
        except Exception:
            pass
        self._cleanup_package_dir()

    def closeEvent(self, event):
        if self._flash_worker and self._flash_worker.isRunning():
            self._flash_worker.cancel("window closing")
            QMessageBox.information(
                self, "Flash cancellation requested",
                "Wait for the current device write to stop, then close the window.",
            )
            event.ignore()
            return
        self._cleanup_package_dir()
        super().closeEvent(event)

    def _on_cancel(self):
        if self._flash_worker:
            self._flash_worker.cancel()
            self.cancel_btn.setEnabled(False)

    def _on_flash_cancelled(self, reason: str):
        self.cancel_btn.setEnabled(False)
        self.flash_btn.setEnabled(True)
        self.progress_card.set_title("Cancelled")
        self._cleanup_package_dir()
