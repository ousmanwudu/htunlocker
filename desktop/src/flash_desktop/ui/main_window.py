"""Main application window for the flash desktop client."""

from PySide6.QtWidgets import (
    QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, QStackedWidget,
    QStatusBar, QDockWidget, QLabel, QMessageBox, QFrame, QToolButton, QMenu,
)
from PySide6.QtCore import Qt
from flash_desktop.api.client import ApiClient
from flash_desktop.api.endpoints import Endpoints
from flash_desktop.config import Config
from flash_desktop.ui.tabs.flash_tab import FlashTab
from flash_desktop.ui.tabs.firmwares_tab import FirmwaresTab
from flash_desktop.ui.tabs.device_tab import DevicesTab
from flash_desktop.ui.tabs.operations_tab import OperationsTab
from flash_desktop.ui.widgets.log_viewer import LogView
from flash_desktop.ui.dashboard import Dashboard
from flash_desktop.ui.settings_dialog import SettingsDialog
from flash_desktop.ui.theme import APP_QSS, DARK_QSS
from flash_desktop.utils.notify import Notifier


class MainWindow(QMainWindow):
    def __init__(self, config: Config, client: ApiClient):
        super().__init__()
        self.config = config
        self.client = client
        self.endpoints = Endpoints(client)
        self.notifier = Notifier(config.app_name)

        self.setWindowTitle(config.app_name)
        self.resize(1280, 820)
        self.setMinimumSize(1100, 700)

        # Log dock — created before tabs so callbacks can reference it
        self.log_view = LogView()
        self.log_dock = QDockWidget("Log", self)
        self.log_dock.setWidget(self.log_view)
        self.log_dock.setAllowedAreas(
            Qt.BottomDockWidgetArea | Qt.RightDockWidgetArea)
        self.addDockWidget(Qt.BottomDockWidgetArea, self.log_dock)
        self.log_dock.hide()

        self.flash_tab = FlashTab(client, self.endpoints)
        (self.flash_config_panel,
         self.flash_workspace,
         self.flash_feedback_panel) = self.flash_tab.detach_workspace_panels()

        self.stack = QStackedWidget()
        self.pages = [
            ("Overview", Dashboard(self.endpoints)),
            ("Flash", self.flash_workspace),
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
        workspace = QWidget()
        workspace_layout = QHBoxLayout(workspace)
        workspace_layout.setContentsMargins(12, 12, 12, 12)
        workspace_layout.setSpacing(12)
        workspace_layout.addWidget(self.stack, 1)
        workspace_layout.addWidget(self.flash_feedback_panel)
        right_layout.addWidget(workspace, 1)
        shell_layout.addWidget(right, 1)
        self.setCentralWidget(shell)
        self._select_page(1)

        self.menuBar().hide()

        # Status bar
        self.setStatusBar(QStatusBar(self))
        self.statusBar().showMessage(f"API endpoint: {config.api_base}")
        self.mode_label = QLabel("Mode: local")
        self.statusBar().addPermanentWidget(self.mode_label)

        self._apply_theme()

    def _build_sidebar(self):
        sidebar = QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(296)
        layout = QVBoxLayout(sidebar)
        layout.setContentsMargins(18, 22, 18, 18)
        layout.setSpacing(6)

        brand = QLabel(self.config.app_name.upper())
        brand.setObjectName("brandTitle")
        subtitle = QLabel("DEVICE SERVICE PLATFORM")
        subtitle.setObjectName("brandSubtitle")
        layout.addWidget(brand)
        layout.addWidget(subtitle)
        layout.addSpacing(28)

        self._nav_buttons = []
        for index in (0, 2):
            label = self.pages[index][0]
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
            self._nav_buttons.append((index, button))
        layout.addWidget(self.flash_config_panel, 1)
        footer = QLabel("Secure local flashing")
        footer.setStyleSheet("color: #98a2b3; font-size: 8pt;")
        layout.addWidget(footer)
        return sidebar

    def _build_header(self):
        header = QFrame()
        header.setObjectName("topBar")
        header.setFixedHeight(104)
        layout = QVBoxLayout(header)
        layout.setContentsMargins(22, 8, 22, 8)
        layout.setSpacing(5)
        title_row = QHBoxLayout()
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
        title_row.addWidget(text)
        title_row.addStretch()
        self.account_button = QToolButton()
        self.account_button.setObjectName("accountButton")
        self.account_button.setText(
            f"{getattr(self.client, '_username', None) or 'Account'}  ▾")
        self.account_button.setPopupMode(QToolButton.InstantPopup)
        account_menu = QMenu(self.account_button)
        settings_act = account_menu.addAction("Settings…")
        settings_act.triggered.connect(self._on_settings)
        toggle_log = account_menu.addAction("Show live log")
        toggle_log.triggered.connect(self.log_dock.show)
        about = account_menu.addAction("About")
        about.triggered.connect(self._on_about)
        account_menu.addSeparator()
        logout_act = account_menu.addAction("Sign out")
        logout_act.triggered.connect(self._on_logout)
        account_menu.addAction("Exit", self.close)
        self.account_button.setMenu(account_menu)
        title_row.addWidget(self.account_button)
        layout.addLayout(title_row)

        nav_row = QHBoxLayout()
        nav_row.setSpacing(6)
        self.workflow_buttons = []
        for label, index in (("Flash", 1), ("Operations", 4), ("Devices", 3)):
            button = QToolButton()
            button.setObjectName("workflowButton")
            button.setText(label)
            button.setCheckable(True)
            button.clicked.connect(lambda checked, i=index: self._select_page(i))
            nav_row.addWidget(button)
            self.workflow_buttons.append((index, button))
        nav_row.addStretch(1)
        layout.addLayout(nav_row)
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
        for page_index, button in self._nav_buttons:
            button.setChecked(index == page_index)
        for page_index, button in self.workflow_buttons:
            button.setChecked(index == page_index)
        page = self.pages[index][1]
        if index == 0:
            page.refresh()
        elif index in (2, 4):
            page.load()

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
            self.client.set_api_base(self.config.api_base)
            self._apply_theme()
            self.statusBar().showMessage(
                f"Settings saved. API endpoint: {self.config.api_base}")

    def _on_logout(self):
        self.client.logout()
        self.close()

    def _on_about(self):
        QMessageBox.about(
            self, "About",
            f"{self.config.app_name} {self.config.app_version}\n\n"
            "MTK / SPD / QCOM flashing client.\n"
            f"API: {self.config.api_base}")

    def closeEvent(self, event):
        worker = next((
            candidate for candidate in (
                self.flash_tab._flash_worker,
                self.flash_tab._read_worker,
            ) if candidate and candidate.isRunning()
        ), None)
        if worker:
            if worker is self.flash_tab._flash_worker:
                worker.cancel("window closing")
            else:
                worker.cancel()
            QMessageBox.information(
                self, "Flash cancellation requested",
                "The current partition will finish before the operation stops.")
            event.ignore()
            return
        if self.flash_tab._sse_worker and self.flash_tab._sse_worker.isRunning():
            self.flash_tab._sse_worker.stop()
            self.flash_tab._sse_worker.wait(1500)
        self.flash_tab._cleanup_package_dir()
        super().closeEvent(event)
