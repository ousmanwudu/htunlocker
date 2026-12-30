import shutil
from PySide6.QtWidgets import (
    QDialog, QFormLayout, QLineEdit, QComboBox, QCheckBox, QSpinBox,
    QDialogButtonBox, QPushButton, QHBoxLayout, QLabel, QMessageBox
)
from flash_desktop.config import Config
from flash_desktop.utils.formatters import format_bytes


class SettingsDialog(QDialog):
    def __init__(self, config: Config, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("Settings")
        self.setMinimumWidth(520)

        form = QFormLayout(self)

        self.api_base = QLineEdit(config.api_base)
        form.addRow("API base URL", self.api_base)

        self.theme = QComboBox()
        self.theme.addItems(["auto", "light", "dark"])
        self.theme.setCurrentText(config.get("theme", "auto"))
        form.addRow("Theme", self.theme)

        self.log_level = QComboBox()
        self.log_level.addItems(["DEBUG", "INFO", "WARNING", "ERROR"])
        self.log_level.setCurrentText(config.get("log_level", "INFO"))
        form.addRow("Log level", self.log_level)

        self.temp_cleanup = QSpinBox()
        self.temp_cleanup.setRange(0, 100)
        self.temp_cleanup.setSuffix(" GB")
        self.temp_cleanup.setValue(int(config.get("temp_cleanup_gb", 5)))
        form.addRow("Temp cleanup threshold", self.temp_cleanup)

        self.notifications = QCheckBox("Show system notifications")
        self.notifications.setChecked(bool(config.get("notifications", True)))
        form.addRow(self.notifications)

        self.confirm_destructive = QCheckBox(
            "Confirm before flashing bootloader partitions")
        self.confirm_destructive.setChecked(
            bool(config.get("confirm_destructive", True)))
        form.addRow(self.confirm_destructive)

        self.proxy = QLineEdit(config.get("proxy", ""))
        self.proxy.setPlaceholderText("http://proxy:8080 (empty = none)")
        form.addRow("HTTP proxy", self.proxy)

        cache_row = QHBoxLayout()
        self.cache_label = QLabel(self._cache_size())
        clear_btn = QPushButton("Clear cache")
        clear_btn.clicked.connect(self._on_clear_cache)
        cache_row.addWidget(self.cache_label)
        cache_row.addWidget(clear_btn)
        form.addRow("Cache", cache_row)

        btns = QDialogButtonBox(
            QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        btns.accepted.connect(self._on_accept)
        btns.rejected.connect(self.reject)
        form.addRow(btns)

    def _cache_size(self) -> str:
        total = 0
        try:
            for p in self.config.cache_dir.rglob("*"):
                if p.is_file():
                    total += p.stat().st_size
        except Exception:
            pass
        return format_bytes(total)

    def _on_clear_cache(self):
        try:
            for p in self.config.cache_dir.iterdir():
                if p.is_dir():
                    shutil.rmtree(p, ignore_errors=True)
                else:
                    p.unlink(missing_ok=True)
            self.cache_label.setText(self._cache_size())
        except Exception as e:
            QMessageBox.warning(self, "Error", str(e))

    def _on_accept(self):
        self.config.set("api_base", self.api_base.text().strip().rstrip("/"))
        self.config.set("theme", self.theme.currentText())
        self.config.set("log_level", self.log_level.currentText())
        self.config.set("temp_cleanup_gb", self.temp_cleanup.value())
        self.config.set("notifications", self.notifications.isChecked())
        self.config.set("confirm_destructive",
                        self.confirm_destructive.isChecked())
        self.config.set("proxy", self.proxy.text().strip())
        self.accept()