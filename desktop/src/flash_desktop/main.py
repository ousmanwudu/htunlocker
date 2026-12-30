import sys

from PySide6.QtWidgets import QApplication, QDialog

from flash_desktop.api.client import ApiClient
from flash_desktop.config import Config
from flash_desktop.ui.login_dialog import LoginDialog
from flash_desktop.ui.main_window import MainWindow
from flash_desktop.ui.theme import APP_QSS


def main() -> int:
    startup_config = Config()
    app = QApplication(sys.argv)
    app.setApplicationName(startup_config.app_name)
    app.setOrganizationName(startup_config.app_name)
    app.setStyleSheet(APP_QSS)

    config = startup_config
    client = ApiClient(config)

    if not client.restore():
        dialog = LoginDialog(config, client)
        if dialog.exec() != QDialog.Accepted:
            return 0

    window = MainWindow(config, client)
    window.show()
    exit_code = app.exec()
    client.close()
    return exit_code


if __name__ == "__main__":
    sys.exit(main())
