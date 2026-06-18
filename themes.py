"""
themes.py — TM
Ran* suite dark teal-green palette and stylesheet constants.
"""

from PySide6.QtGui import QFont

# ── Color palette ─────────────────────────────────────────────────────────────
BG       = "#2C5446"
MANTLE   = "#234038"
CRUST    = "#1a2f28"
PANEL    = "#1f3a30"
BORDER   = "#3a6b58"
SURFACE2 = "#345c4a"

FG       = "#d4e8df"
FG_DIM   = "#7aaa90"
FG_LBL   = "#5a8a70"

RAN_CLR  = "#00e676"   # locked — primary accent green
ACCENT   = "#00e676"
ACCENT2  = "#FDA769"
PEACH    = "#FDA769"
WARN     = "#FEC868"
ERROR    = "#d62828"
SUCCESS  = "#00e676"
TEAL     = "#00bfa5"

# ── Fonts ─────────────────────────────────────────────────────────────────────
FONT_MAIN  = QFont(); FONT_MAIN.setPointSize(10)
FONT_BOLD  = QFont(); FONT_BOLD.setPointSize(10);  FONT_BOLD.setBold(True)
FONT_SMALL = QFont(); FONT_SMALL.setPointSize(9)
FONT_MONO  = QFont("Monospace"); FONT_MONO.setPointSize(10)
FONT_HDR   = QFont(); FONT_HDR.setPointSize(14);   FONT_HDR.setBold(True)
FONT_SEC   = QFont(); FONT_SEC.setPointSize(10);   FONT_SEC.setBold(True)

# ── Stylesheets ───────────────────────────────────────────────────────────────
_BTN_SS = f"""
    QPushButton {{
        background: {PANEL}; border: 1px solid {BORDER};
        border-radius: 6px; color: {ACCENT}; padding: 4px 12px;
        font-weight: 500;
    }}
    QPushButton:hover   {{ background: {SURFACE2}; border-color: {ACCENT}; }}
    QPushButton:pressed {{ background: {BORDER}; }}
    QPushButton:disabled {{ color: {FG_DIM}; border-color: {BORDER}; }}
"""

_BTN_PRIMARY_SS = f"""
    QPushButton {{
        background: {ACCENT}; border: 1px solid {ACCENT};
        border-radius: 6px; color: {CRUST}; padding: 4px 14px;
        font-weight: 600;
    }}
    QPushButton:hover   {{ background: #00ff8a; border-color: #00ff8a; }}
    QPushButton:pressed {{ background: #00c060; }}
    QPushButton:disabled {{ background: {PANEL}; color: {FG_DIM}; border-color: {BORDER}; }}
"""

_ENTRY_SS = f"""
    QLineEdit {{
        background: {MANTLE}; border: 1px solid {BORDER};
        border-radius: 6px; color: {FG}; padding: 4px 10px;
        selection-background-color: {ACCENT}; selection-color: {CRUST};
    }}
    QLineEdit:focus {{
        border-color: {ACCENT};
        border-left: 3px solid {ACCENT};
        background: {BG};
    }}
    QLineEdit[readOnly="true"] {{ color: {FG_DIM}; background: {PANEL}; }}
"""

_COMBO_SS = f"""
    QComboBox {{
        background: {MANTLE}; border: 1px solid {BORDER};
        border-radius: 6px; color: {FG}; padding: 4px 10px;
    }}
    QComboBox:focus {{ border-color: {ACCENT}; }}
    QComboBox::drop-down {{ border: none; width: 20px; }}
    QComboBox QAbstractItemView {{
        background: {PANEL}; color: {FG}; border: 1px solid {BORDER};
        selection-background-color: {ACCENT}; selection-color: {CRUST};
        outline: none;
    }}
"""

_CHK_SS = f"""
    QCheckBox {{
        color: {FG}; background: transparent; spacing: 6px;
    }}
    QCheckBox::indicator {{
        width: 14px; height: 14px;
        border: 1px solid {BORDER}; border-radius: 3px;
        background: {MANTLE};
    }}
    QCheckBox::indicator:checked {{
        background: {ACCENT}; border-color: {ACCENT};
    }}
"""

_SCROLL_SS = f"""
    QScrollBar:vertical {{
        background: {MANTLE}; width: 8px; margin: 0;
    }}
    QScrollBar::handle:vertical {{
        background: {BORDER}; border-radius: 4px; min-height: 20px;
    }}
    QScrollBar::handle:vertical:hover {{ background: {ACCENT}; }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{ height: 0; }}
    QScrollBar:horizontal {{
        background: {MANTLE}; height: 8px; margin: 0;
    }}
    QScrollBar::handle:horizontal {{
        background: {BORDER}; border-radius: 4px; min-width: 20px;
    }}
    QScrollBar::handle:horizontal:hover {{ background: {ACCENT}; }}
    QScrollBar::add-line:horizontal, QScrollBar::sub-line:horizontal {{ width: 0; }}
"""

_TAB_SS = f"""
    QTabWidget::pane {{
        border: 1px solid {BORDER}; border-radius: 6px;
        background: {PANEL};
    }}
    QTabBar::tab {{
        background: {MANTLE}; color: {FG_DIM};
        padding: 6px 16px; border-top-left-radius: 6px;
        border-top-right-radius: 6px;
        border: 1px solid {BORDER}; border-bottom: none;
        margin-right: 2px;
    }}
    QTabBar::tab:selected {{
        background: {PANEL}; color: {ACCENT}; font-weight: 600;
    }}
    QTabBar::tab:hover:!selected {{ background: {SURFACE2}; color: {FG}; }}
"""

APP_SS = f"""
    QMainWindow, QWidget {{ background: {BG}; color: {FG}; }}
    QLabel {{ background: transparent; color: {FG}; }}
    QFrame {{ background: transparent; }}
    QToolTip {{
        background: {PANEL}; color: {FG}; border: 1px solid {BORDER};
        border-radius: 4px; padding: 4px 8px;
    }}
    QMessageBox {{ background: {MANTLE}; color: {FG}; }}
    QFileDialog {{ background: {MANTLE}; color: {FG}; }}
"""
