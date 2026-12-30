"""Progress card widget: title + progress bar + step label."""

from PySide6.QtWidgets import QVBoxLayout, QLabel, QProgressBar, QWidget


class ProgressCard(QWidget):
    def __init__(self):
        super().__init__()
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 12, 12, 12)
        layout.setSpacing(6)

        self.title_label = QLabel("Idle")
        self.title_label.setStyleSheet("font-weight: bold; font-size: 13px;")
        layout.addWidget(self.title_label)

        self.step_label = QLabel("")
        self.step_label.setStyleSheet("color: #666; font-size: 11px;")
        layout.addWidget(self.step_label)

        self.bar = QProgressBar()
        self.bar.setRange(0, 100)
        self.bar.setValue(0)
        layout.addWidget(self.bar)

    def set_title(self, text: str):
        self.title_label.setText(text)

    def set_progress(self, pct: int, step: str = ""):
        self.bar.setValue(max(0, min(100, pct)))
        if step:
            self.step_label.setText(step)
