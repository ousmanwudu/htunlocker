"""Flash tab: download firmware package, scan USB, select partitions, and flash locally."""

import re, shutil, tempfile
from pathlib import Path
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QComboBox, QPushButton,
    QLabel, QListWidget, QListWidgetItem, QMessageBox,
    QGroupBox, QCheckBox, QFrame
)
from PySide6.QtCore import Qt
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

        layout = QHBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 14)
        layout.setSpacing(12)

        self.config_panel = QFrame()
        self.config_panel.setObjectName("toolPanel")
        self.config_panel.setMinimumWidth(250)
        self.config_panel.setMaximumWidth(300)
        config_layout = QVBoxLayout(self.config_panel)
        config_layout.setContentsMargins(14, 14, 14, 14)
        config_layout.setSpacing(10)
        config_heading = QLabel("Configuration")
        config_heading.setObjectName("panelHeading")
        config_layout.addWidget(config_heading)

        self.work_panel = QFrame()
        self.work_panel.setObjectName("toolPanel")
        work_layout = QVBoxLayout(self.work_panel)
        work_layout.setContentsMargins(16, 14, 16, 14)
        work_layout.setSpacing(10)
        work_heading = QLabel("Flash workspace")
        work_heading.setObjectName("panelHeading")
        work_layout.addWidget(work_heading)

        self.feedback_panel = QFrame()
        self.feedback_panel.setObjectName("toolPanel")
        self.feedback_panel.setMinimumWidth(270)
        self.feedback_panel.setMaximumWidth(320)
        feedback_layout = QVBoxLayout(self.feedback_panel)
        feedback_layout.setContentsMargins(14, 14, 14, 14)
        feedback_layout.setSpacing(10)
        feedback_heading = QLabel("Device & job status")
        feedback_heading.setObjectName("panelHeading")
        feedback_layout.addWidget(feedback_heading)
        layout.addWidget(self.config_panel)
        layout.addWidget(self.work_panel, 1)
        layout.addWidget(self.feedback_panel)

        # --- Device and firmware selectors ---
        fw_box = QGroupBox("Device profile")
        fw_layout = QVBoxLayout(fw_box)
        fw_layout.setSpacing(8)
        self.chipset_combo = QComboBox()
        self.chipset_combo.addItem("All chipsets / SoCs")
        self.chipset_combo.currentIndexChanged.connect(
            self._on_chipset_changed)
        self.fw_combo = QComboBox()
        self.fw_combo.setMinimumWidth(0)
        self.fw_combo.currentIndexChanged.connect(self._on_firmware_changed)
        fw_layout.addWidget(QLabel("Chipset / SoC"))
        fw_layout.addWidget(self.chipset_combo)
        fw_layout.addWidget(QLabel("Model / firmware package"))
        fw_layout.addWidget(self.fw_combo)
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.load_firmwares)
        self.download_btn = QPushButton("Download package")
        self.download_btn.clicked.connect(self._on_download_package)
        self.download_btn.setEnabled(False)
        fw_layout.addWidget(self.fw_combo)
        firmware_buttons = QHBoxLayout()
        firmware_buttons.addWidget(self.refresh_btn)
        firmware_buttons.addWidget(self.download_btn, 1)
        fw_layout.addLayout(firmware_buttons)
        config_layout.addWidget(fw_box)

        files_box = QGroupBox("Package files")
        files_layout = QVBoxLayout(files_box)
        self.package_files = QLabel("Download a package to inspect its files.")
        self.package_files.setObjectName("mutedLabel")
        self.package_files.setWordWrap(True)
        files_layout.addWidget(self.package_files)
        config_layout.addWidget(files_box)

        # --- Device ---
        dev_box = QGroupBox("Connection")
        dev_layout = QVBoxLayout(dev_box)
        dev_layout.setSpacing(8)
        self.device_label = QLabel("Not connected")
        self.device_label.setWordWrap(True)
        self.scan_btn = QPushButton("Scan USB")
        self.scan_btn.clicked.connect(self._on_scan)
        dev_layout.addWidget(self.scan_btn)
        dev_layout.addWidget(self.device_label)
        config_layout.addWidget(dev_box)
        config_layout.addStretch(1)

        # --- Partitions ---
        part_box = QGroupBox("Partitions")
        part_layout = QVBoxLayout(part_box)
        self.part_list = QListWidget()
        self.part_list.setSelectionMode(QListWidget.NoSelection)
        self.part_list.itemChanged.connect(self._on_partition_changed)
        self.all_check = QCheckBox("Select all partitions (dangerous)")
        self.all_check.setTristate(True)
        self.all_check.stateChanged.connect(self._on_all_check)
        part_layout.addWidget(self.part_list)
        part_layout.addWidget(self.all_check)
        work_layout.addWidget(part_box, 1)

        # --- Progress ---
        prog_box = QGroupBox("Operation")
        prog_layout = QVBoxLayout(prog_box)
        self.progress_card = ProgressCard()
        self.flash_btn = QPushButton("Flash selected partitions")
        self.flash_btn.setEnabled(False)
        self.flash_btn.clicked.connect(self._on_flash)
        self.cancel_btn = QPushButton("Stop after current partition")
        self.cancel_btn.setEnabled(False)
        self.cancel_btn.clicked.connect(self._on_cancel)
        prog_layout.addWidget(self.progress_card)
        btns = QHBoxLayout()
        self.flash_btn.setObjectName("primaryButton")
        self.cancel_btn.setObjectName("dangerButton")
        btns.addWidget(self.flash_btn)
        btns.addWidget(self.cancel_btn)
        prog_layout.addLayout(btns)
        work_layout.addWidget(prog_box)

        account_box = QFrame()
        account_box.setObjectName("contentCard")
        account_layout = QVBoxLayout(account_box)
        account_layout.setContentsMargins(12, 10, 12, 10)
        account_layout.setSpacing(3)
        account_title = QLabel("Account")
        account_title.setObjectName("sectionLabel")
        self.account_name = QLabel(
            getattr(self.client, "_username", None) or "Loading account…")
        self.account_name.setStyleSheet("font-weight: 700;")
        self.account_role = QLabel("Checking access…")
        self.account_role.setObjectName("mutedLabel")
        account_layout.addWidget(account_title)
        account_layout.addWidget(self.account_name)
        account_layout.addWidget(self.account_role)
        feedback_layout.addWidget(account_box)

        self.connection_status = QLabel("●  No device detected")
        self.connection_status.setObjectName("statusWarning")
        feedback_layout.addWidget(self.connection_status)
        self.job_summary = QLabel("Ready when you are\n\nSelect a firmware package, download its files, then choose the partitions to write.")
        self.job_summary.setObjectName("jobSummary")
        self.job_summary.setWordWrap(True)
        feedback_layout.addWidget(self.job_summary)
        log_title = QLabel("Live activity")
        log_title.setObjectName("sectionLabel")
        feedback_layout.addWidget(log_title)
        self.activity_log = QListWidget()
        self.activity_log.setObjectName("activityLog")
        self.activity_log.addItem("Waiting for a device scan…")
        feedback_layout.addWidget(self.activity_log, 1)

        self._flash_worker: FlashWorker | None = None
        self._sse_worker: SseWorker | None = None
        self._syncing_partitions = False
        self._last_progress_step = ""
        self.load_firmwares()
        run_async(
            self.endpoints.me,
            self._on_account_loaded,
            on_error=lambda _message: self.account_role.setText(
                "Account details unavailable"))

    def detach_workspace_panels(self):
        """Return the persistent side panels and center workspace to the app shell."""
        panels = (self.config_panel, self.work_panel, self.feedback_panel)
        for panel in panels:
            self.layout().removeWidget(panel)
            panel.setParent(None)
        return panels

    # ---- firmware loading ----
    def load_firmwares(self):
        self.fw_combo.clear()
        self.fw_combo.addItem("Loading firmware packages…", None)
        self.fw_combo.setEnabled(False)
        self.chipset_combo.setEnabled(False)
        self.refresh_btn.setEnabled(False)
        self.firmware_list = []

        def do():
            return self.endpoints.list_firmwares()

        def on_done(items):
            self.firmware_list = items
            chipsets = sorted({
                f.get("chipset", "").strip() for f in items
                if f.get("chipset")
            })
            self.chipset_combo.blockSignals(True)
            self.chipset_combo.clear()
            self.chipset_combo.addItem("All chipsets / SoCs")
            self.chipset_combo.addItems(chipsets)
            self.chipset_combo.blockSignals(False)
            self._populate_firmware_models()
            self.fw_combo.setEnabled(True)
            self.chipset_combo.setEnabled(True)
            self.refresh_btn.setEnabled(True)

        def on_error(message):
            self.fw_combo.clear()
            self.fw_combo.addItem("Could not load firmware packages", None)
            self.fw_combo.setEnabled(True)
            self.chipset_combo.setEnabled(True)
            self.refresh_btn.setEnabled(True)
            self._log_activity(f"Firmware list unavailable: {message}")

        run_async(do, on_done, on_error=on_error)

    def _populate_firmware_models(self):
        chipset = self.chipset_combo.currentText()
        items = self.firmware_list
        if chipset != "All chipsets / SoCs":
            items = [f for f in items if f.get("chipset") == chipset]
        self.fw_combo.blockSignals(True)
        self.fw_combo.clear()
        self.fw_combo.addItem(
            "Select a model / package…" if items else "No matching packages",
            None)
        for firmware in items:
            self.fw_combo.addItem(
                f"{firmware.get('name', 'Unnamed')} · {firmware.get('chipset', '?')}",
                firmware.get("id"))
        self.fw_combo.blockSignals(False)
        self._on_firmware_changed(self.fw_combo.currentIndex())

    def _on_chipset_changed(self, _index):
        if self.firmware_list:
            self._populate_firmware_models()

    def _on_account_loaded(self, account):
        self.account_name.setText(account.get("username") or "Account")
        role = account.get("role") or "User"
        state = "Active" if account.get("is_active", True) else "Inactive"
        self.account_role.setText(f"{role.title()} · {state}")

    def _on_firmware_changed(self, _idx):
        fid = self.fw_combo.currentData()
        self.selected_firmware = None
        self.part_list.clear()
        self.partition_images.clear()
        self._cleanup_package_dir()
        self.package_files.setText("Download a package to inspect its files.")
        self.all_check.setCheckState(Qt.Unchecked)
        self.flash_btn.setEnabled(False)
        if fid is None:
            self.download_btn.setEnabled(False)
            return
        self.download_btn.setEnabled(True)
        self.selected_firmware = next(
            (f for f in self.firmware_list if f.get("id") == fid), None)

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
            file_names = [Path(path).name for path in result["images"].values()]
            self.package_files.setText("\n".join(file_names) or "No files found")
            self.job_summary.setText(
                f"Firmware ready\n{fw.get('name', 'Selected package')}\n\n"
                f"{len(result['images'])} files available")
            self._log_activity("Firmware package downloaded")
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
                item = QListWidgetItem(pname)
                item.setFlags(Qt.ItemIsEnabled | Qt.ItemIsUserCheckable)
                item.setCheckState(Qt.Unchecked)
                self.part_list.addItem(item)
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
        self.connection_status.setText("●  Scanning USB")
        self.connection_status.setObjectName("statusWarning")
        self.connection_status.style().unpolish(self.connection_status)
        self.connection_status.style().polish(self.connection_status)
        self._log_activity("Scanning USB devices")
        worker = UsbScanWorker()

        def on_devices(devs):
            if not devs:
                self.device_label.setText("No supported device found")
                self.connection_status.setText("●  No device detected")
                self._log_activity("No supported USB device found")
                return
            lines = [f"{d['family']} / {d['mode']}" for d in devs]
            self.device_label.setText(" | ".join(lines))
            self.connection_status.setText("●  Device detected")
            self.connection_status.setObjectName("statusSuccess")
            self.connection_status.style().unpolish(self.connection_status)
            self.connection_status.style().polish(self.connection_status)
            self._log_activity("Detected " + ", ".join(lines))

        worker.devices.connect(on_devices)
        def on_error(message):
            self.device_label.setText(f"Scan error: {message}")
            self.connection_status.setText("●  Scan failed")
            self._log_activity(f"USB scan failed: {message}")
        worker.error.connect(on_error)
        worker.start()
        self._usb_worker = worker

    # ---- select all ----
    def _on_all_check(self, state):
        if self._syncing_partitions:
            return
        checked = state == Qt.Checked
        self._syncing_partitions = True
        for row in range(self.part_list.count()):
            self.part_list.item(row).setCheckState(
                Qt.Checked if checked else Qt.Unchecked)
        self._syncing_partitions = False

    def _on_partition_changed(self, _item):
        if self._syncing_partitions:
            return
        count = self.part_list.count()
        checked = sum(
            self.part_list.item(row).checkState() == Qt.Checked
            for row in range(count))
        self._syncing_partitions = True
        if count and checked == count:
            self.all_check.setCheckState(Qt.Checked)
        elif checked:
            self.all_check.setCheckState(Qt.PartiallyChecked)
        else:
            self.all_check.setCheckState(Qt.Unchecked)
        self._syncing_partitions = False

    # ---- flash ----
    def _on_flash(self):
        if not self.selected_firmware:
            return
        selected = [
            self.part_list.item(row).text()
            for row in range(self.part_list.count())
            if self.part_list.item(row).checkState() == Qt.Checked
        ]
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
        self._flash_worker.progress.connect(self._on_flash_progress)
        self._flash_worker.finished.connect(self._on_flash_done)
        self._flash_worker.cancelled.connect(self._on_flash_cancelled)
        self.flash_btn.setEnabled(False)
        self.cancel_btn.setEnabled(True)
        self.fw_combo.setEnabled(False)
        self.refresh_btn.setEnabled(False)
        self.download_btn.setEnabled(False)
        self.progress_card.set_title("Flashing…")
        self._last_progress_step = ""
        self.job_summary.setText(
            f"Flash in progress\n{len(selected)} partition(s) selected.")
        self._log_activity("Flash operation started")
        self._flash_worker.start()

    def _on_flash_done(self, ok: bool, message: str, result: dict):
        self.flash_btn.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        self.fw_combo.setEnabled(True)
        self.refresh_btn.setEnabled(True)
        self.download_btn.setEnabled(self.selected_firmware is not None)
        if ok:
            self.progress_card.set_title("Done")
            self.progress_card.set_progress(100, "complete")
            self.job_summary.setText(
                "Operation complete\nAll selected partitions were written successfully.")
            self._log_activity("Flash operation completed")
            QMessageBox.information(self, "Success", "Flash completed.")
        else:
            self.progress_card.set_title("Failed")
            self.job_summary.setText("Operation failed\nReview the error details and live activity.")
            self._log_activity(f"Flash failed: {message}")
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
        self.part_list.clear()
        self.all_check.setCheckState(Qt.Unchecked)
        self.package_files.setText("Download a package to inspect its files.")
        self.job_summary.setText(self.job_summary.text() + "\n\nDownload the package again before starting another flash.")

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

    def _on_flash_progress(self, percent: int, step: str):
        self.progress_card.set_progress(percent, step)
        if step != self._last_progress_step:
            self._last_progress_step = step
            self.job_summary.setText(f"Flash in progress\n{percent}% · {step}")
            self._log_activity(f"{percent}%  {step}")

    def _log_activity(self, message: str):
        self.activity_log.addItem(message)
        self.activity_log.scrollToBottom()

    def _on_flash_cancelled(self, reason: str):
        self.cancel_btn.setEnabled(False)
        self.flash_btn.setEnabled(False)
        self.fw_combo.setEnabled(True)
        self.refresh_btn.setEnabled(True)
        self.download_btn.setEnabled(self.selected_firmware is not None)
        self.progress_card.set_title("Cancelled")
        self._log_activity(f"Operation cancelled: {reason}")
        self._cleanup_package_dir()
        self.part_list.clear()
        self.all_check.setCheckState(Qt.Unchecked)
        self.package_files.setText("Download a package to inspect its files.")
        self.job_summary.setText(
            "Operation cancelled\nDownload the package again before retrying.")
