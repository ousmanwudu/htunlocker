"""Main application window for the flash desktop client."""

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget,
    QStatusBar, QDockWidget, QLabel, QMessageBox, QFrame, QToolButton,
)
from PySide6.QtCore import Qt
from PySide6.QtGui import QAction
from flash_desktop.api.client import ApiClient
from flash_desktop.api.endpoints import Endpoints
from flash_desktop.config import Config
from flash_desktop.ui.tabs.flash_tab import FlashTab
from flash_desktop.ui.tabs.firmwares_tab import FirmwaresTab
from flash_desktop.ui.tabs.device_tab import DevicesTab
from flash_desktop.ui.tabs.operations_tab import OperationsTab
from flash_desktop.ui.widgets.log_viewer import LogView
from flash_desktop.ui.dashboard import Dashboard
from flash_desktop.ui.dialogs.settings_dialog import SettingsDialog
from flash_desktop.ui.theme import APP_QSS, DARK_QSS
from flash_desktop.utils.notify import Notifier


class MainWindow(QMainWindow):
    def __init__(self, config: Config, client: ApiClient):
        super().__init__()
        self.config = config
        self.client = client
        self.endpoints = Endpoints(client)
        self.notifier = Notifier()

        self.setWindowTitle("HT Unlocker")
        self.resize(1280, 820)
        self.setMinimumSize(960, 640)

        # Log dock — created before tabs so callbacks can reference it
        self.log_view = LogView()
        self.log_dock = QDockWidget("Log", self)
        self.log_dock.setWidget(self.log_view)
        self.log_dock.setAllowedAreas(
            Qt.BottomDockWidgetArea | Qt.RightDockWidgetArea)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.log_dock)

        self.stack = QStackedWidget()
        self.pages = [
            ("Overview", Dashboard()),
            ("Flash", FlashTab(client, self.endpoints)),
            ("Firmwares", FirmwaresTab(client, self.endpoints)),
            ("Devices", DevicesTab(client, self.endpoints)),
            ("Operations", OperationsTab(client, self.endpoints)),
        ]
        for _, page in self.pages:
            self.stack.addWidget(page)

        shell = QWidget()
        shell_layout = QHBoxLayout(shell)
        shell_layout.setContentsMargins(0, 0, 0, 0)
        shell_layout.setSpacing(0)
        shell_layout.addWidget(self._build_sidebar())

        right = QWidget()
        right_layout = QVBoxLayout(right)
        right_layout.setContentsMargins(0, 0, 0, 0)
        right_layout.setSpacing(0)
        right_layout.addWidget(self._build_header())

        right_layout.addWidget(self.stack, 1)
        shell_layout.addWidget(right, 1)
        self.setCentralWidget(shell)
        self._nav_buttons[0].setChecked(True)
        self._select_page(0)

        # Menu bar
        menu = self.menuBar()
        file_menu = menu.addMenu("File")
        settings_act = QAction("Settings…", self)
        settings_act.triggered.connect(self._on_settings)
        file_menu.addAction(settings_act)
        logout_act = QAction("Sign out", self)
        logout_act.triggered.connect(self._on_logout)
        file_menu.addAction(logout_act)
        file_menu.addSeparator()
        exit_act = QAction("Exit", self)
        exit_act.triggered.connect(self.close)
        file_menu.addAction(exit_act)

        view_menu = menu.addMenu("View")
        toggle_log = self.log_dock.toggleViewAction()
        toggle_log.setText("Show log")
        view_menu.addAction(toggle_log)

        help_menu = menu.addMenu("Help")
        about = QAction("About", self)
        about.triggered.connect(self._on_about)
        help_menu.addAction(about)

        # Status bar
        self.setStatusBar(QStatusBar(self))
        self.statusBar().showMessage(f"Connected to {config.api_base}")
        self.mode_label = QLabel("Mode: local")
        self.statusBar().addPermanentWidget(self.mode_label)

        self._apply_theme()

    def _build_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(220)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 22, 18, 18)
        layout.setSpacing(6)

        brand = QLabel("HT UNLOCKER")
        brand.setObjectName("brandTitle")
        subtitle = QLabel("DEVICE SERVICE PLATFORM")
        subtitle.setObjectName("brandSubtitle")
        layout.addWidget(brand)
        layout.addWidget(subtitle)
        layout.addSpacing(28)

        self._nav_buttons = []
        for index, (label, _) in enumerate(self.pages):
            button = QToolButton()
            button.setObjectName("navButton")
            button.setText(label)
            button.setCheckable(True)
            button.setAutoExclusive(True)
            button.setToolButtonStyle(Qt.ToolButtonTextOnly)
            button.setSizePolicy(button.sizePolicy().horizontalPolicy(),
                                 button.sizePolicy().verticalPolicy())
            button.setMinimumHeight(42)
            button.clicked.connect(lambda checked, i=index: self._select_page(i))
            layout.addWidget(button)
            self._nav_buttons.append(button)
        layout.addStretch()
        footer = QLabel("Secure local flashing")
        footer.setStyleSheet("color: #98a2b3; font-size: 8pt;")
        layout.addWidget(footer)
        return sidebar

    def _build_header(self):
        header = QFrame()
        header.setObjectName("topBar")
        header.setFixedHeight(82)
        layout = QHBoxLayout(header)
        layout.setContentsMargins(28, 12, 28, 12)
        self.page_title = QLabel("Overview")
        self.page_title.setObjectName("pageTitle")
        self.page_subtitle = QLabel("Monitor and manage device service operations")
        self.page_subtitle.setObjectName("pageSubtitle")
        text = QWidget()
        text_layout = QVBoxLayout(text)
        text_layout.setContentsMargins(0, 0, 0, 0)
        text_layout.setSpacing(2)
        text_layout.addWidget(self.page_title)
        text_layout.addWidget(self.page_subtitle)
        layout.addWidget(text)
        layout.addStretch()
        self.account_label = QLabel("Administrator")
        self.account_label.setStyleSheet(
            "background: #eeefff; color: #4444b8; padding: 8px 12px;"
            "border-radius: 14px; font-weight: 600;")
        layout.addWidget(self.account_label)
        return header

    def _select_page(self, index: int):
        self.stack.setCurrentIndex(index)
        label = self.pages[index][0]
        self.page_title.setText(label)
        subtitles = {
            "Overview": "Monitor and manage device service operations",
            "Flash": "Prepare firmware and write partitions safely",
            "Firmwares": "Browse, register, and maintain firmware packages",
            "Devices": "Detect and inspect connected supported devices",
            "Operations": "Review flash history and operation status",
        }
        self.page_subtitle.setText(subtitles[label])
        if index < len(self._nav_buttons):
            self._nav_buttons[index].setChecked(True)

    def _apply_theme(self):
        theme = self.config.get("theme", "auto")
        if theme == "dark":
            self.setStyleSheet(DARK_QSS)
        elif theme == "light":
            self.setStyleSheet(APP_QSS)
        else:
            self.setStyleSheet(APP_QSS)

    def _on_settings(self):
        dlg = SettingsDialog(self.config, self)
        if dlg.exec():
            self._apply_theme()
            self.statusBar().showMessage(
                f"Settings saved. API: {self.config.api_base}")

    def _on_logout(self):
        self.client.logout()
        self.close()

    def _on_about(self):
        QMessageBox.about(
            self, "About",
            "Flash Platform Desktop\n\n"
            "MTK / SPD / QCOM flashing client.\n"
            f"API: {self.config.api_base}")