"""Settings dialog for the flash desktop client."""

from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QHBoxLayout, QLabel, QLineEdit,
    QPushButton, QDialogButtonBox, QMessageBox,
)
from flash_desktop.config import Config


class SettingsDialog(QDialog):
    def __init__(self, config: Config, parent=None):
        super().__init__(parent)
        self.config = config
        self.setWindowTitle("Settings")
        self.setMinimumWidth(450)

        layout = QVBoxLayout(self)

        # API base URL
        api_row = QHBoxLayout()
        api_row.addWidget(QLabel("API Base URL:"))
        self.api_edit = QLineEdit()
        self.api_edit.setText(config.api_base)
        api_row.addWidget(self.api_edit)
        layout.addLayout(api_row)

        # Buttons
        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save |
            QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._on_save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

        self.status = QLabel("")
        layout.addWidget(self.status)

    def _on_save(self):
        self.config.api_base = self.api_edit.text().strip()
        self.status.setText("Settings saved")
        self.accept()

"""Compatibility import for the canonical settings dialog."""

from flash_desktop.ui.dialogs.settings_dialog import SettingsDialog

__all__ = ["SettingsDialog"]
