from datetime import datetime
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QPlainTextEdit, QComboBox,
    QPushButton, QFileDialog, QLabel
)
from PySide6.QtGui import QTextCursor, QColor, QTextCharFormat


LEVELS = ["DEBUG", "INFO", "WARNING", "ERROR"]
COLORS = {
    "DEBUG": "#757575", "INFO": "#1565c0",
    "WARNING": "#ef6c00", "ERROR": "#c62828",
}


class LogView(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(4, 4, 4, 4)

        top = QHBoxLayout()
        self.level_filter = QComboBox()
        self.level_filter.addItems(["ALL"] + LEVELS)
        self.level_filter.setCurrentText("INFO")
        self.level_filter.currentTextChanged.connect(self._on_filter_change)

        self.export_btn = QPushButton("Export")
        self.export_btn.clicked.connect(self._on_export)
        self.clear_btn = QPushButton("Clear")
        self.clear_btn.clicked.connect(self._on_clear)

        top.addWidget(QLabel("Level:"))
        top.addWidget(self.level_filter)
        top.addStretch()
        top.addWidget(self.export_btn)
        top.addWidget(self.clear_btn)
        layout.addLayout(top)

        self.text = QPlainTextEdit()
        self.text.setReadOnly(True)
        self.text.setStyleSheet(
            "font-family: monospace; font-size: 9pt;")
        self.text.setMaximumBlockCount(5000)
        layout.addWidget(self.text)

        self._entries: list[tuple[str, str, str]] = []
        self._filter = "INFO"

    def append(self, level: str, message: str):
        ts = datetime.now().strftime("%H:%M:%S.%f")[:-3]
        lvl = level.upper()
        self._entries.append((ts, lvl, message))
        if self._allows(lvl):
            self._write(ts, lvl, message)

    def _allows(self, level: str) -> bool:
        if self._filter == "ALL":
            return True
        try:
            return LEVELS.index(level) >= LEVELS.index(self._filter)
        except ValueError:
            return True

    def _write(self, ts: str, level: str, message: str):
        fmt = QTextCharFormat()
        fmt.setForeground(QColor(COLORS.get(level, "#000000")))
        cursor = self.text.textCursor()
        cursor.movePosition(QTextCursor.End)
        cursor.insertText(f"[{ts}] {level:7s} {message}\n", fmt)
        self.text.setTextCursor(cursor)
        self.text.ensureCursorVisible()

    def _on_filter_change(self, level: str):
        self._filter = level
        self.text.clear()
        for ts, lvl, msg in self._entries:
            if self._allows(lvl):
                self._write(ts, lvl, msg)

    def _on_clear(self):
        self._entries.clear()
        self.text.clear()

    def _on_export(self):
        path, _ = QFileDialog.getSaveFileName(
            self, "Export log", "flash-desktop.log",
            "Log files (*.log *.txt)")
        if not path:
            return
        with open(path, "w") as f:
            for ts, lvl, msg in self._entries:
                f.write(f"[{ts}] {lvl:7s} {msg}\n")