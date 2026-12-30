"""Shared visual system for the desktop application."""

COLORS = {
    "navy": "#241044",
    "ink": "#29213a",
    "muted": "#766d85",
    "surface": "#ffffff",
    "canvas": "#f5f3f8",
    "line": "#e6e0ed",
    "brand": "#6925c4",
    "brand_dark": "#4d168f",
    "brand_soft": "#f0e7fc",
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
    background: #38156d;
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
    background: #6925c4;
    border-left: 4px solid #ffd000;
}}
QFrame#topBar {{
    background: #6925c4;
    border-bottom: 1px solid {COLORS["line"]};
}}
QFrame#topBar QLabel#pageTitle, QFrame#topBar QLabel#pageSubtitle {{ color: white; }}
QToolButton#workflowButton {{
    color: white; background: transparent; border: none;
    border-radius: 0; padding: 7px 20px; font-weight: 700;
}}
QToolButton#workflowButton:hover {{ background: #7d3bdd; }}
QToolButton#workflowButton:checked {{
    color: #241044; background: #ffd000; border-radius: 5px;
}}
QToolButton#accountButton {{
    color: #241044; background: #ffd000; border: none;
    border-radius: 6px; padding: 8px 12px; font-weight: 700;
}}
QToolButton#accountButton:hover {{ background: #ffe04a; }}
QFrame#toolPanel {{
    background: {COLORS["surface"]}; border: 1px solid {COLORS["line"]};
    border-radius: 10px;
}}
QLabel#panelHeading {{ color: #38156d; font-size: 13pt; font-weight: 700; }}
QLabel#sectionLabel {{ color: {COLORS["muted"]}; font-weight: 700; }}
QLabel#mutedLabel {{ color: {COLORS["muted"]}; }}
QLabel#jobSummary {{ background: #f7f3fb; border: 1px solid {COLORS["line"]};
    border-radius: 8px; padding: 12px; color: {COLORS["ink"]}; }}
QLabel#statusWarning {{ color: #a15b00; background: #fff5db; border-radius: 7px; padding: 9px; font-weight: 700; }}
QLabel#statusSuccess {{ color: #087443; background: #e8f8ef; border-radius: 7px; padding: 9px; font-weight: 700; }}
QListWidget#activityLog {{ font-family: "Consolas", monospace; font-size: 9pt; }}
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
    background: #6925c4;
    border-color: #6925c4;
    color: white;
}}
QPushButton#primaryButton:hover {{
    background: #4d168f;
}}
QPushButton#secondaryButton {{
    color: #4d168f; background: #f0e7fc; border-color: #d6bff2;
}}
QPushButton#warningButton {{
    color: #6a4b00; background: #fff3bf; border-color: #f0d86a;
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
    min-height: 18px;
    max-height: 18px;
    border: none;
    border-radius: 5px;
    background: #eaecf0;
    text-align: center;
    color: #241044;
    font-weight: 700;
}}
QProgressBar::chunk {{
    background: #6925c4;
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

DARK_QSS = (
    APP_QSS
    .replace(COLORS["canvas"], "#17131e")
    .replace(COLORS["surface"], "#241e2c")
    .replace(COLORS["ink"], "#eee7f5")
    .replace(COLORS["muted"], "#b6a9c5")
    .replace(COLORS["line"], "#41364e")
    .replace(COLORS["brand_soft"], "#382b49")
    .replace("#f9fafb", "#2b2434")
    .replace("#f2f4f7", "#302938")
    .replace("#eaecf0", "#393141")
    .replace("#f7f3fb", "#2b2434")
)
