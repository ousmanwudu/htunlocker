from PySide6.QtWidgets import (
    QDialog, QVBoxLayout, QLineEdit, QPushButton, QLabel,
    QCheckBox, QHBoxLayout, QFrame
)
from PySide6.QtCore import Qt
from flash_desktop.api.client import ApiClient
from flash_desktop.workers.api_worker import run_async
from flash_desktop.config import Config


class LoginDialog(QDialog):
    def __init__(self, config: Config, client: ApiClient):
        super().__init__()
        self.config = config
        self.client = client
        self.setWindowTitle(f"Sign in · {config.app_name}")
        self.setMinimumWidth(430)
        self.setMinimumHeight(520)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(48, 42, 48, 42)
        layout.setSpacing(12)
        brand = QLabel(config.app_name.upper())
        brand.setAlignment(Qt.AlignCenter)
        brand.setStyleSheet("color: #4444b8; font-size: 18pt; font-weight: 700;")
        title = QLabel("Welcome back")
        title.setAlignment(Qt.AlignCenter)
        title.setStyleSheet("font-size: 20pt; font-weight: 700;")
        subtitle = QLabel("Sign in to manage your device service workspace")
        subtitle.setAlignment(Qt.AlignCenter)
        subtitle.setWordWrap(True)
        subtitle.setStyleSheet("color: #667085;")
        layout.addWidget(brand)
        layout.addWidget(title)
        layout.addWidget(subtitle)
        layout.addSpacing(18)
        self.username = QLineEdit()
        self.username.setPlaceholderText("Username or email")
        self.password = QLineEdit()
        self.password.setPlaceholderText("Password")
        self.password.setEchoMode(QLineEdit.Password)
        self.remember = QCheckBox("Remember username")

        self.status = QLabel("")
        self.status.setWordWrap(True)
        self.status.setStyleSheet("color: #d92d20;")

        self.btn = QPushButton("Sign In")
        self.btn.setObjectName("primaryButton")
        self.btn.setDefault(True)
        self.btn.clicked.connect(self._on_login)

        layout.addWidget(QLabel("USERNAME"))
        layout.addWidget(self.username)
        layout.addWidget(QLabel("PASSWORD"))
        layout.addWidget(self.password)
        layout.addWidget(self.remember)
        layout.addWidget(self.status)
        layout.addWidget(self.btn)
        layout.addStretch()

        last = self.config.get("last_username")
        if last:
            self.username.setText(last)
            self.remember.setChecked(True)

    def _on_login(self):
        user = self.username.text().strip()
        pwd = self.password.text()
        if not user or not pwd:
            self.status.setText("Username and password required")
            return
        self.btn.setEnabled(False)
        self.status.setText("Signing in…")
        self.status.setStyleSheet("color: gray;")

        def do_login():
            self.client.login(user, pwd)
            return True

        def on_done(_):
            if self.remember.isChecked():
                self.config.set("last_username", user)
            self.accept()

        def on_err(msg: str):
            self.btn.setEnabled(True)
            self.status.setStyleSheet("color: red;")
            self.status.setText(f"Login failed: {msg}")

        run_async(do_login, on_done, on_err)