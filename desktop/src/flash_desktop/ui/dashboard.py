"""Overview dashboard for the desktop client."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QGridLayout,
)
from PySide6.QtCore import Qt


class Dashboard(QWidget):
    """Main dashboard view showing recent activity and device status."""

    def __init__(self, parent=None):
        super().__init__(parent)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(18)

        intro = QLabel("Workspace overview")
        intro.setStyleSheet("font-size: 15pt; font-weight: 700;")
        layout.addWidget(intro)

        cards = QHBoxLayout()
        cards.setSpacing(14)
        cards.addWidget(self._metric_card("Ready", "Device workflow", "#ecfdf3", "#039855"))
        cards.addWidget(self._metric_card("Local", "Secure execution", "#eeefff", "#4444b8"))
        cards.addWidget(self._metric_card("Online", "Service connection", "#eff8ff", "#175cd3"))
        layout.addLayout(cards)

        activity = QFrame()
        activity.setObjectName("contentCard")
        activity_layout = QVBoxLayout(activity)
        activity_layout.setContentsMargins(20, 18, 20, 18)
        heading = QLabel("Getting started")
        heading.setStyleSheet("font-size: 12pt; font-weight: 700;")
        activity_layout.addWidget(heading)
        for number, title, detail in [
            ("01", "Connect a device", "Use Devices to scan local USB interfaces."),
            ("02", "Choose firmware", "Select a registered package in Firmwares."),
            ("03", "Flash safely", "Review partitions before starting a local operation."),
        ]:
            row = QHBoxLayout()
            badge = QLabel(number)
            badge.setFixedSize(34, 34)
            badge.setAlignment(Qt.AlignCenter)
            badge.setStyleSheet(
                "background: #eeefff; color: #4444b8; border-radius: 17px;"
                "font-weight: 700;"
            )
            copy = QVBoxLayout()
            copy_title = QLabel(title)
            copy_title.setStyleSheet("font-weight: 700;")
            copy_detail = QLabel(detail)
            copy_detail.setStyleSheet("color: #667085;")
            copy.addWidget(copy_title)
            copy.addWidget(copy_detail)
            row.addWidget(badge)
            row.addLayout(copy, 1)
            activity_layout.addLayout(row)
        layout.addWidget(activity)
        layout.addStretch()

    def _metric_card(self, value, label, background, color):
        card = QFrame()
        card.setObjectName("contentCard")
        layout = QVBoxLayout(card)
        layout.setContentsMargins(18, 16, 18, 16)
        value_label = QLabel(value)
        value_label.setStyleSheet(
            f"background: {background}; color: {color}; padding: 7px 10px;"
            "border-radius: 6px; font-size: 13pt; font-weight: 700;"
        )
        value_label.setFixedWidth(105)
        layout.addWidget(value_label)
        name = QLabel(label)
        name.setStyleSheet("color: #667085; font-weight: 600;")
        layout.addWidget(name)
        return card
