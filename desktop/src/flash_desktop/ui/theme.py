"""Shared visual system for the desktop application."""

COLORS = {
    "navy": "#101828",
    "ink": "#182230",
    "muted": "#667085",
    "surface": "#ffffff",
    "canvas": "#f5f7fb",
    "line": "#e4e7ec",
    "brand": "#5b5bd6",
    "brand_dark": "#4444b8",
    "brand_soft": "#eeefff",
    "success": "#039855",
    "success_soft": "#ecfdf3",
    "warning": "#dc6803",
    "danger": "#d92d20",
}

APP_QSS = f"""
* {{
    font-family: "Segoe UI", "Inter", "Arial";
    font-size: 10pt;
}}
QWidget {{
    color: {COLORS["ink"]};
}}
QMainWindow, QDialog {{
    background: {COLORS["canvas"]};
}}
QLabel#pageTitle {{
    color: {COLORS["navy"]};
    font-size: 22pt;
    font-weight: 700;
}}
QLabel#pageSubtitle {{
    color: {COLORS["muted"]};
    font-size: 10pt;
}}
QFrame#sidebar {{
    background: {COLORS["navy"]};
    border: none;
}}
QFrame#sidebar QLabel {{
    color: #d0d5dd;
}}
QLabel#brandTitle {{
    color: white;
    font-size: 15pt;
    font-weight: 700;
}}
QLabel#brandSubtitle {{
    color: #98a2b3;
    font-size: 8pt;
}}
QToolButton#navButton {{
    color: #d0d5dd;
    background: transparent;
    border: none;
    border-radius: 8px;
    padding: 11px 14px;
    text-align: left;
    font-weight: 600;
}}
QToolButton#navButton:hover {{
    color: white;
    background: #344054;
}}
QToolButton#navButton:checked {{
    color: white;
    background: {COLORS["brand"]};
}}
QFrame#topBar {{
    background: {COLORS["surface"]};
    border-bottom: 1px solid {COLORS["line"]};
}}
QFrame#contentCard, QGroupBox {{
    background: {COLORS["surface"]};
    border: 1px solid {COLORS["line"]};
    border-radius: 10px;
}}
QGroupBox {{
    margin-top: 12px;
    padding: 14px 12px 12px 12px;
    font-weight: 600;
}}
QGroupBox::title {{
    subcontrol-origin: margin;
    left: 12px;
    padding: 0 6px;
    color: {COLORS["ink"]};
}}
QPushButton {{
    min-height: 32px;
    padding: 7px 14px;
    background: {COLORS["surface"]};
    border: 1px solid #d0d5dd;
    border-radius: 7px;
    color: {COLORS["ink"]};
    font-weight: 600;
}}
QPushButton:hover {{
    background: #f9fafb;
    border-color: #98a2b3;
}}
QPushButton:pressed {{
    background: #f2f4f7;
}}
QPushButton:disabled {{
    color: #98a2b3;
    background: #f2f4f7;
    border-color: #eaecf0;
}}
QPushButton#primaryButton {{
    background: {COLORS["brand"]};
    border-color: {COLORS["brand"]};
    color: white;
}}
QPushButton#primaryButton:hover {{
    background: {COLORS["brand_dark"]};
}}
QPushButton#dangerButton {{
    color: {COLORS["danger"]};
    border-color: #fecdca;
}}
QLineEdit, QComboBox, QSpinBox {{
    min-height: 34px;
    padding: 6px 10px;
    background: {COLORS["surface"]};
    border: 1px solid #d0d5dd;
    border-radius: 7px;
    selection-background-color: {COLORS["brand"]};
}}
QLineEdit:focus, QComboBox:focus, QSpinBox:focus {{
    border: 1px solid {COLORS["brand"]};
}}
QComboBox::drop-down {{
    border: none;
    width: 24px;
}}
QListWidget, QTableWidget, QPlainTextEdit, QTextEdit {{
    background: {COLORS["surface"]};
    border: 1px solid {COLORS["line"]};
    border-radius: 8px;
    outline: none;
}}
QTableWidget::item {{
    padding: 8px 6px;
}}
QTableWidget::item:selected {{
    background: {COLORS["brand_soft"]};
    color: {COLORS["ink"]};
}}
QHeaderView::section {{
    background: #f9fafb;
    color: {COLORS["muted"]};
    border: none;
    border-bottom: 1px solid {COLORS["line"]};
    padding: 9px 6px;
    font-weight: 600;
}}
QProgressBar {{
    min-height: 10px;
    max-height: 10px;
    border: none;
    border-radius: 5px;
    background: #eaecf0;
    text-align: center;
}}
QProgressBar::chunk {{
    background: {COLORS["brand"]};
    border-radius: 5px;
}}
QStatusBar {{
    background: {COLORS["surface"]};
    border-top: 1px solid {COLORS["line"]};
    color: {COLORS["muted"]};
}}
QMenuBar {{
    background: {COLORS["surface"]};
    border-bottom: 1px solid {COLORS["line"]};
}}
QMenuBar::item {{
    padding: 7px 10px;
}}
QDockWidget {{
    titlebar-close-icon: none;
    titlebar-normal-icon: none;
}}
QDockWidget::title {{
    background: #f9fafb;
    border: 1px solid {COLORS["line"]};
    padding: 7px;
}}
"""

DARK_QSS = APP_QSS.replace(COLORS["canvas"], "#121826")
