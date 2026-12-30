import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication, QDialog

APP_ROOT = Path(__file__).resolve().parents[3]
for shared_path in (APP_ROOT, APP_ROOT / "mtkclient"):
    if shared_path.is_dir() and str(shared_path) not in sys.path:
        sys.path.insert(0, str(shared_path))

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
