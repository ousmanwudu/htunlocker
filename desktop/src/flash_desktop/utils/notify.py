from PySide6.QtWidgets import QSystemTrayIcon, QApplication


class Notifier:
    """
    Thin wrapper over QSystemTrayIcon.showMessage.
    On Linux this routes through org.freedesktop.Notifications via
    Qt's platform integration; on macOS/Windows it uses the native
    notification center.
    """
    def __init__(self, app_name: str = ""):
        self.tray = None
        if QSystemTrayIcon.isSystemTrayAvailable():
            self.tray = QSystemTrayIcon(QApplication.instance())
            self.tray.setToolTip(app_name)
            self.tray.show()

    def notify(self, title: str, message: str,
               level: str = "info") -> None:
        if not self.tray:
            return
        icon = {
            "info":    QSystemTrayIcon.Information,
            "warning": QSystemTrayIcon.Warning,
            "error":   QSystemTrayIcon.Critical,
        }.get(level, QSystemTrayIcon.Information)
        self.tray.showMessage(title, message, icon, 5000)