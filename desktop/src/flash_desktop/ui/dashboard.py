"""Overview dashboard for the desktop client."""

from __future__ import annotations

from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLabel, QFrame, QGridLayout,
)
from PySide6.QtCore import Qt
from flash_desktop.api.endpoints import Endpoints
from flash_desktop.workers.api_worker import run_async


class Dashboard(QWidget):
    """Main dashboard view showing recent activity and device status."""

    def __init__(self, endpoints: Endpoints, parent=None):
        super().__init__(parent)
        self.endpoints = endpoints
        self._metric_values = {}
        layout = QVBoxLayout(self)
        layout.setContentsMargins(28, 24, 28, 24)
        layout.setSpacing(18)

        intro = QLabel("Workspace overview")
        intro.setStyleSheet("font-size: 15pt; font-weight: 700;")
        layout.addWidget(intro)

        cards = QHBoxLayout()
        cards.setSpacing(14)
        self.connection_card = self._metric_card("Checking", "Service connection", "#eff8ff", "#175cd3")
        self.operation_card = self._metric_card("—", "Recent operations", "#eeefff", "#4444b8")
        self.workflow_card = self._metric_card("Ready", "Device workflow", "#ecfdf3", "#039855")
        cards.addWidget(self.connection_card)
        cards.addWidget(self.operation_card)
        cards.addWidget(self.workflow_card)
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
        self.refresh()

    def refresh(self):
        run_async(
            self._load_summary,
            on_done=self._render_summary,
            on_error=lambda _: self._set_connection("Offline", "#fff1f3", "#d92d20"),
        )

    def _load_summary(self):
        health = self.endpoints.health()
        operations = self.endpoints.list_operations(limit=50)
        return health, operations

    def _render_summary(self, result):
        health, operations = result
        status = str(health.get("status", "ok")).title()
        self._set_connection(status, "#ecfdf3", "#039855")
        self.operation_card.findChild(QLabel).setText(str(len(operations)))

    def _set_connection(self, status, background, color):
        label = self.connection_card.findChild(QLabel)
        label.setText(status)
        label.setStyleSheet(
            f"background: {background}; color: {color}; padding: 7px 10px;"
            "border-radius: 6px; font-size: 13pt; font-weight: 700;"
        )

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
