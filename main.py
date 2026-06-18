"""
main.py — RanTM
Transfer Matrix Viewer for ELEGANT .mpr files.
"""

import sys
import os
from pathlib import Path

from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QLabel, QPushButton,
    QLineEdit, QCheckBox, QFileDialog, QMessageBox,
    QHBoxLayout, QVBoxLayout, QGridLayout, QSizePolicy,
    QFrame, QCompleter, QPlainTextEdit, QGroupBox,
    QRadioButton, QButtonGroup, QScrollArea,
)
from PySide6.QtCore import Qt, QStringListModel, QThread, Signal, QObject
from PySide6.QtGui import QFont, QPainter, QPen, QColor, QAction

import numpy as np

from themes import (
    BG, MANTLE, CRUST, PANEL, BORDER, SURFACE2,
    FG, FG_DIM, FG_LBL, RAN_CLR, ACCENT, ACCENT2, PEACH,
    WARN, ERROR, SUCCESS, TEAL,
    FONT_MAIN, FONT_BOLD, FONT_SMALL, FONT_MONO, FONT_HDR, FONT_SEC,
    _BTN_SS, _BTN_PRIMARY_SS, _ENTRY_SS, _CHK_SS, _SCROLL_SS, APP_SS,
)
from parser import parse_mpr
from matrix_math import compute_transfer_matrix, compute_segment_matrices
from exporter import export_segment, format_matrix_display


# ── Worker thread for file parsing ───────────────────────────────────────────
class ParseWorker(QObject):
    finished  = Signal(dict)
    error     = Signal(str)

    def __init__(self, filepath):
        super().__init__()
        self.filepath = filepath

    def run(self):
        try:
            data = parse_mpr(self.filepath)
            self.finished.emit(data)
        except Exception as e:
            self.error.emit(str(e))


# ── Logo widget ───────────────────────────────────────────────────────────────
class _TMLogoWidget(QWidget):
    """Simple TM logo — 6×6 grid of colored squares representing a matrix."""
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(64, 64)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        cell = 9
        gap  = 1
        off_x = 5
        off_y = 5

        # Color bands — diagonal in accent, off-diagonal in dim teal
        for i in range(6):
            for j in range(6):
                if i == j:
                    color = QColor(RAN_CLR)
                elif abs(i - j) == 1:
                    color = QColor(TEAL)
                    color.setAlpha(180)
                else:
                    color = QColor(PANEL)
                    color.setAlpha(200)
                x = off_x + j * (cell + gap)
                y = off_y + i * (cell + gap)
                p.fillRect(x, y, cell, cell, color)

        # Border
        p.setPen(QPen(QColor(BORDER), 1))
        total = 6 * cell + 5 * gap
        p.drawRect(off_x - 1, off_y - 1, total + 1, total + 1)


# ── Element name autocomplete entry ──────────────────────────────────────────
class ElementEntry(QWidget):
    """Label + QLineEdit with live autocomplete from element name list."""

    def __init__(self, label_text, parent=None):
        super().__init__(parent)
        self.setStyleSheet("background: transparent;")
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(3)

        lbl = QLabel(label_text)
        lbl.setFont(FONT_SEC)
        lbl.setStyleSheet(f"color: {ACCENT2};")
        layout.addWidget(lbl)

        self.entry = QLineEdit()
        self.entry.setFont(FONT_MONO)
        self.entry.setStyleSheet(_ENTRY_SS)
        self.entry.setPlaceholderText("type element name…")
        self.entry.setMinimumWidth(200)
        layout.addWidget(self.entry)

        self._completer = QCompleter([])
        self._completer.setCaseSensitivity(Qt.CaseInsensitive)
        self._completer.setFilterMode(Qt.MatchContains)
        self._completer.setMaxVisibleItems(12)
        self._completer.popup().setStyleSheet(
            f"background: {PANEL}; color: {FG}; border: 1px solid {BORDER};"
            f" selection-background-color: {ACCENT}; selection-color: {CRUST};"
        )
        self.entry.setCompleter(self._completer)

    def set_names(self, names):
        model = QStringListModel(names)
        self._completer.setModel(model)

    def text(self):
        return self.entry.text().strip()

    def setText(self, t):
        self.entry.setText(t)

    def clear(self):
        self.entry.clear()


# ── Matrix display panel ──────────────────────────────────────────────────────
class MatrixPanel(QWidget):
    """Displays a 6×6 R matrix and optional C vector in monospace."""

    def __init__(self, title, parent=None):
        super().__init__(parent)
        self.setStyleSheet(f"background: {PANEL}; border: 1px solid {BORDER}; border-radius: 8px;")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(10, 8, 10, 8)
        layout.setSpacing(4)

        hdr = QLabel(title)
        hdr.setFont(FONT_SEC)
        hdr.setStyleSheet(f"color: {ACCENT2}; border: none;")
        layout.addWidget(hdr)

        self._det_lbl = QLabel("")
        self._det_lbl.setFont(FONT_SMALL)
        self._det_lbl.setStyleSheet(f"color: {FG_DIM}; border: none;")
        layout.addWidget(self._det_lbl)

        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet(f"background: {BORDER}; border: none;")
        sep.setFixedHeight(1)
        layout.addWidget(sep)

        self._text = QPlainTextEdit()
        self._text.setReadOnly(True)
        self._text.setFont(FONT_MONO)
        self._text.setStyleSheet(
            f"QPlainTextEdit {{ background: {MANTLE}; color: {FG}; "
            f"border: none; border-radius: 4px; padding: 4px; }}"
        )
        self._text.setMinimumHeight(200)
        layout.addWidget(self._text)

        self._show_c = True

    def set_show_c(self, val):
        self._show_c = val

    def setTitle(self, title):
        # Find the header label (first child label)
        for child in self.children():
            from PySide6.QtWidgets import QLabel as _QL
            if isinstance(child, _QL) and child is not self._det_lbl:
                child.setText(title)
                break

    def display(self, R, C, det=None, direction_label=""):
        self._text.setPlainText(
            format_matrix_display(R, C, include_c=self._show_c)
        )
        if det is not None:
            color = SUCCESS if abs(det - 1.0) < 1e-6 else WARN
            self._det_lbl.setText(
                f"det(R) = {det:+.10f}   {direction_label}"
            )
            self._det_lbl.setStyleSheet(f"color: {color}; border: none;")

    def clear(self):
        self._text.clear()
        self._det_lbl.setText("")


# ── Export dialog ─────────────────────────────────────────────────────────────
class ExportDialog(QWidget):
    """Panel with export options — embedded in the main window."""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(
            f"background: {PANEL}; border: 1px solid {BORDER}; border-radius: 8px;"
        )
        layout = QVBoxLayout(self)
        layout.setContentsMargins(12, 10, 12, 10)
        layout.setSpacing(8)

        hdr = QLabel("Export Options")
        hdr.setFont(FONT_SEC)
        hdr.setStyleSheet(f"color: {ACCENT2}; border: none;")
        layout.addWidget(hdr)

        # What to include
        inc_lbl = QLabel("Include in output:")
        inc_lbl.setFont(FONT_SMALL)
        inc_lbl.setStyleSheet(f"color: {FG_DIM}; border: none;")
        layout.addWidget(inc_lbl)

        self.chk_elem   = QCheckBox("Element matrix (per-element R)")
        self.chk_concat = QCheckBox("Cumulative matrix M(from→element)")
        self.chk_cvec   = QCheckBox("C vector")
        self.chk_elem.setChecked(True)
        self.chk_concat.setChecked(True)
        self.chk_cvec.setChecked(True)
        for chk in (self.chk_elem, self.chk_concat, self.chk_cvec):
            chk.setFont(FONT_MAIN)
            chk.setStyleSheet(_CHK_SS)
            layout.addWidget(chk)

        # Format
        sep = QFrame(); sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet(f"background: {BORDER}; border: none;"); sep.setFixedHeight(1)
        layout.addWidget(sep)

        fmt_lbl = QLabel("Format:")
        fmt_lbl.setFont(FONT_SMALL)
        fmt_lbl.setStyleSheet(f"color: {FG_DIM}; border: none;")
        layout.addWidget(fmt_lbl)

        self._fmt_group = QButtonGroup(self)
        self.rb_text = QRadioButton("Formatted text (.txt)")
        self.rb_csv  = QRadioButton("CSV / spreadsheet (.csv)")
        self.rb_text.setChecked(True)
        for rb in (self.rb_text, self.rb_csv):
            rb.setFont(FONT_MAIN)
            rb.setStyleSheet(
                f"QRadioButton {{ color: {FG}; background: transparent; spacing: 6px; }}"
                f"QRadioButton::indicator {{ width:13px; height:13px; border:1px solid {BORDER};"
                f" border-radius:7px; background:{MANTLE}; }}"
                f"QRadioButton::indicator:checked {{ background:{ACCENT}; border-color:{ACCENT}; }}"
            )
            self._fmt_group.addButton(rb)
            layout.addWidget(rb)

        # Export button
        self.btn_export = QPushButton("Export…")
        self.btn_export.setFont(FONT_BOLD)
        self.btn_export.setStyleSheet(_BTN_PRIMARY_SS)
        self.btn_export.setEnabled(False)
        layout.addWidget(self.btn_export)

    @property
    def include_element(self):
        return self.chk_elem.isChecked()

    @property
    def include_concat(self):
        return self.chk_concat.isChecked()

    @property
    def include_c(self):
        return self.chk_cvec.isChecked()

    @property
    def fmt(self):
        return 'csv' if self.rb_csv.isChecked() else 'text'


# ── Twiss & Dispersion Panel ──────────────────────────────────────────────────
class TwissPanel(QWidget):
    """
    Input initial Twiss and dispersion parameters, display propagated values
    at the currently viewed element using its cumulative transfer matrix.
    """

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setStyleSheet(
            f"QWidget {{ background: {PANEL}; border: 1px solid {BORDER}; border-radius: 8px; }}"
        )
        self._R = None   # current 6×6 cumulative matrix
        self._elem_name = ""

        root_v = QVBoxLayout(self)
        root_v.setContentsMargins(12, 10, 12, 10)
        root_v.setSpacing(8)

        # Header
        hdr = QLabel("Twiss & Dispersion Propagation")
        hdr.setFont(FONT_SEC)
        hdr.setStyleSheet(f"color: {ACCENT2}; border: none;")
        root_v.addWidget(hdr)

        sep = self._sep()
        root_v.addWidget(sep)

        # Scroll area for all content
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setStyleSheet(
            f"QScrollArea {{ background: transparent; border: none; }}" + _SCROLL_SS
        )
        inner = QWidget(); inner.setStyleSheet("background: transparent;")
        inner_v = QVBoxLayout(inner)
        inner_v.setContentsMargins(0, 0, 0, 0)
        inner_v.setSpacing(10)

        # ── Input section ─────────────────────────────────────────────────────
        in_lbl = QLabel("Initial conditions at FROM:")
        in_lbl.setFont(FONT_SMALL)
        in_lbl.setStyleSheet(f"color: {FG_DIM}; border: none;")
        inner_v.addWidget(in_lbl)

        # Twiss inputs — x and y side by side in a grid
        grid = QGridLayout(); grid.setSpacing(4); grid.setColumnStretch(1,1); grid.setColumnStretch(3,1)

        self._inputs = {}
        params = [
            ('βx',  'beta_x',  'm',    0), ('βy',  'beta_y',  'm',    1),
            ('αx',  'alpha_x', '',     2), ('αy',  'alpha_y', '',     3),
            ('ηx',  'eta_x',   'm',    4), ('ηy',  'eta_y',   'm',    5),
            ("η'x", 'etap_x',  'rad',  6), ("η'y", 'etap_y',  'rad',  7),
        ]
        for row_idx, (pairs) in enumerate([(params[i], params[i+1]) for i in range(0, len(params), 2)]):
            for col_offset, (sym, key, unit, _) in enumerate(pairs):
                lbl = QLabel(f"{sym}:")
                lbl.setFont(FONT_SMALL)
                lbl.setStyleSheet(f"color: {PEACH}; border: none;")
                lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                entry = QLineEdit("0.0")
                entry.setFont(FONT_MONO)
                entry.setStyleSheet(_ENTRY_SS)
                entry.setFixedHeight(24)
                entry.setFixedWidth(90)
                if unit:
                    unit_lbl = QLabel(unit)
                    unit_lbl.setFont(FONT_SMALL)
                    unit_lbl.setStyleSheet(f"color: {FG_DIM}; border: none;")
                else:
                    unit_lbl = QLabel("")
                    unit_lbl.setStyleSheet("border: none;")
                grid.addWidget(lbl,     row_idx, col_offset*3 + 0)
                grid.addWidget(entry,   row_idx, col_offset*3 + 1)
                grid.addWidget(unit_lbl,row_idx, col_offset*3 + 2)
                self._inputs[key] = entry

        inner_v.addLayout(grid)

        # Propagate button
        self._btn_prop = QPushButton("Propagate")
        self._btn_prop.setFont(FONT_BOLD)
        self._btn_prop.setStyleSheet(_BTN_PRIMARY_SS)
        self._btn_prop.setEnabled(False)
        self._btn_prop.clicked.connect(self._propagate)
        inner_v.addWidget(self._btn_prop)

        inner_v.addWidget(self._sep())

        # ── Output section ────────────────────────────────────────────────────
        self._out_elem_lbl = QLabel("Propagated values:")
        self._out_elem_lbl.setFont(FONT_SMALL)
        self._out_elem_lbl.setStyleSheet(f"color: {FG_DIM}; border: none;")
        inner_v.addWidget(self._out_elem_lbl)

        # Output display — two columns x | y
        out_grid = QGridLayout(); out_grid.setSpacing(4)
        out_grid.setColumnStretch(1,1); out_grid.setColumnStretch(3,1)

        # Headers
        hx = QLabel("Horizontal (x)")
        hx.setFont(FONT_SEC)
        hx.setStyleSheet(f"color: {RAN_CLR}; border: none;")
        hy = QLabel("Vertical (y)")
        hy.setFont(FONT_SEC)
        hy.setStyleSheet(f"color: {ACCENT2}; border: none;")
        out_grid.addWidget(hx, 0, 0, 1, 2)
        out_grid.addWidget(hy, 0, 2, 1, 2)

        out_params = [
            ('βx',  'out_beta_x',  'm',   RAN_CLR),  ('βy',  'out_beta_y',  'm',   ACCENT2),
            ('αx',  'out_alpha_x', '',    RAN_CLR),  ('αy',  'out_alpha_y', '',    ACCENT2),
            ('γx',  'out_gamma_x', 'm⁻¹', RAN_CLR),  ('γy',  'out_gamma_y', 'm⁻¹', ACCENT2),
            ('ηx',  'out_eta_x',   'm',   RAN_CLR),  ('ηy',  'out_eta_y',   'm',   ACCENT2),
            ("η'x", 'out_etap_x',  'rad', RAN_CLR),  ("η'y", 'out_etap_y',  'rad', ACCENT2),
        ]
        self._outputs = {}
        for row_idx, (pairs) in enumerate([(out_params[i], out_params[i+1]) for i in range(0, len(out_params), 2)]):
            for col_offset, (sym, key, unit, color) in enumerate(pairs):
                lbl = QLabel(f"{sym}:")
                lbl.setFont(FONT_SMALL)
                lbl.setStyleSheet(f"color: {color}; border: none;")
                lbl.setAlignment(Qt.AlignRight | Qt.AlignVCenter)
                val_lbl = QLabel("—")
                val_lbl.setFont(FONT_MONO)
                val_lbl.setStyleSheet(f"color: {FG}; border: none;")
                unit_lbl = QLabel(unit)
                unit_lbl.setFont(FONT_SMALL)
                unit_lbl.setStyleSheet(f"color: {FG_DIM}; border: none;")
                out_grid.addWidget(lbl,     row_idx+1, col_offset*2 + 0)
                out_grid.addWidget(val_lbl, row_idx+1, col_offset*2 + 1)
                self._outputs[key] = val_lbl

        inner_v.addLayout(out_grid)
        inner_v.addStretch()

        scroll.setWidget(inner)
        root_v.addWidget(scroll)

    def _sep(self):
        s = QFrame(); s.setFrameShape(QFrame.HLine)
        s.setStyleSheet(f"background: {BORDER}; border: none;"); s.setFixedHeight(1)
        return s

    def set_matrix(self, R, elem_name):
        """Set the current cumulative matrix and trigger display update."""
        self._R = R
        self._elem_name = elem_name
        self._btn_prop.setEnabled(True)
        self._out_elem_lbl.setText(f"Propagated values at  {elem_name}:")
        self._propagate()

    def _get_input(self, key):
        try:
            return float(self._inputs[key].text())
        except ValueError:
            return 0.0

    def _propagate(self):
        if self._R is None:
            return
        from matrix_math import propagate_twiss, propagate_dispersion

        tw = propagate_twiss(
            self._R,
            self._get_input('beta_x'),  self._get_input('alpha_x'),
            self._get_input('beta_y'),  self._get_input('alpha_y'),
        )
        disp = propagate_dispersion(
            self._R,
            self._get_input('eta_x'),   self._get_input('etap_x'),
            self._get_input('eta_y'),   self._get_input('etap_y'),
        )

        for key, val in {**tw, **disp}.items():
            out_key = f'out_{key}'
            if out_key in self._outputs:
                self._outputs[out_key].setText(f"{val:+.6e}")

        # Flag unphysical gamma
        for plane in ('x', 'y'):
            g = tw[f'gamma_{plane}']
            color = ERROR if g < 0 else FG
            self._outputs[f'out_gamma_{plane}'].setStyleSheet(f"color: {color}; border: none;")


# ── Main window ───────────────────────────────────────────────────────────────
class TMMainWindow(QMainWindow):

    def __init__(self):
        super().__init__()
        self.setWindowTitle("RanTM — Transfer Matrix Viewer")
        self.resize(1200, 820)
        self.setStyleSheet(APP_SS)

        self._data        = None   # parsed mpr data
        self._filepath    = None
        self._thread      = None
        self._worker      = None
        self._seg_results = None   # last computed segment
        self._last_result_R = None

        self._build_ui()

    # ── UI construction ───────────────────────────────────────────────────────
    def _build_ui(self):
        central = QWidget()
        self.setCentralWidget(central)
        root = QHBoxLayout(central)
        root.setContentsMargins(12, 12, 12, 12)
        root.setSpacing(12)

        # ── Left panel ────────────────────────────────────────────────────────
        left = QWidget()
        left.setFixedWidth(320)
        left.setStyleSheet("background: transparent;")
        left_v = QVBoxLayout(left)
        left_v.setContentsMargins(0, 0, 0, 0)
        left_v.setSpacing(10)
        root.addWidget(left)

        # Header / logo
        hdr_w = QWidget()
        hdr_w.setStyleSheet(f"background: {MANTLE}; border-radius: 8px;")
        hdr_h = QHBoxLayout(hdr_w)
        hdr_h.setContentsMargins(10, 8, 10, 8)
        hdr_h.setSpacing(10)
        logo = _TMLogoWidget()
        hdr_h.addWidget(logo)
        title_v = QVBoxLayout()
        t1 = QLabel("RanTM")
        t1.setFont(FONT_HDR)
        t1.setStyleSheet(f"color: {RAN_CLR}; background: transparent;")
        t2 = QLabel("Transfer Matrix Viewer")
        t2.setFont(FONT_SMALL)
        t2.setStyleSheet(f"color: {FG_DIM}; background: transparent;")
        title_v.addWidget(t1)
        title_v.addWidget(t2)
        hdr_h.addLayout(title_v)
        hdr_h.addStretch()
        left_v.addWidget(hdr_w)

        # File load section
        file_box = self._make_group("File", left_v)
        fb_v = QVBoxLayout(file_box)
        fb_v.setContentsMargins(10, 8, 10, 8)
        fb_v.setSpacing(6)

        self._file_lbl = QLabel("No file loaded")
        self._file_lbl.setFont(FONT_SMALL)
        self._file_lbl.setStyleSheet(f"color: {FG_DIM};")
        self._file_lbl.setWordWrap(True)
        fb_v.addWidget(self._file_lbl)

        self._btn_load = QPushButton("Load .mpr file…")
        self._btn_load.setFont(FONT_BOLD)
        self._btn_load.setStyleSheet(_BTN_PRIMARY_SS)
        self._btn_load.clicked.connect(self._load_file)
        fb_v.addWidget(self._btn_load)

        self._info_lbl = QLabel("")
        self._info_lbl.setFont(FONT_SMALL)
        self._info_lbl.setStyleSheet(f"color: {FG_DIM};")
        fb_v.addWidget(self._info_lbl)

        # Element selection
        elem_box = self._make_group("Element Selection", left_v)
        eb_v = QVBoxLayout(elem_box)
        eb_v.setContentsMargins(10, 8, 10, 8)
        eb_v.setSpacing(10)

        self._entry_from = ElementEntry("FROM element")
        self._entry_to   = ElementEntry("TO element")
        eb_v.addWidget(self._entry_from)
        eb_v.addWidget(self._entry_to)

        # Swap button
        swap_h = QHBoxLayout()
        self._btn_swap = QPushButton("⇅  Swap FROM / TO")
        self._btn_swap.setFont(FONT_MAIN)
        self._btn_swap.setStyleSheet(_BTN_SS)
        self._btn_swap.setEnabled(False)
        self._btn_swap.clicked.connect(self._swap_elements)
        swap_h.addWidget(self._btn_swap)
        eb_v.addLayout(swap_h)

        # Show C vector toggle
        self._chk_show_c = QCheckBox("Show C vector")
        self._chk_show_c.setChecked(True)
        self._chk_show_c.setFont(FONT_MAIN)
        self._chk_show_c.setStyleSheet(_CHK_SS)
        self._chk_show_c.toggled.connect(self._on_show_c_toggled)
        eb_v.addWidget(self._chk_show_c)

        # Compute button
        self._btn_compute = QPushButton("Compute Matrix")
        self._btn_compute.setFont(FONT_BOLD)
        self._btn_compute.setStyleSheet(_BTN_PRIMARY_SS)
        self._btn_compute.setEnabled(False)
        self._btn_compute.clicked.connect(self._compute)
        eb_v.addWidget(self._btn_compute)

        self._status_lbl = QLabel("")
        self._status_lbl.setFont(FONT_SMALL)
        self._status_lbl.setStyleSheet(f"color: {FG_DIM};")
        self._status_lbl.setWordWrap(True)
        eb_v.addWidget(self._status_lbl)

        # Export panel
        self._export_panel = ExportDialog()
        self._export_panel.btn_export.clicked.connect(self._export)
        left_v.addWidget(self._export_panel)

        # Plot panel
        plot_box = self._make_group("Plot R Elements", left_v)
        pb_v = QVBoxLayout(plot_box)
        pb_v.setContentsMargins(10, 8, 10, 8)
        pb_v.setSpacing(6)

        plot_lbl = QLabel("Elements (e.g. R12, R56):")
        plot_lbl.setFont(FONT_SMALL)
        plot_lbl.setStyleSheet(f"color: {FG_DIM};")
        pb_v.addWidget(plot_lbl)

        self._plot_entry = QLineEdit()
        self._plot_entry.setFont(FONT_MONO)
        self._plot_entry.setStyleSheet(_ENTRY_SS)
        self._plot_entry.setPlaceholderText("R12, R34, R56")
        # Autocomplete from all 36 valid Rij options
        _all_rij = [f"R{i}{j}" for i in range(1,7) for j in range(1,7)]
        _plot_completer = QCompleter(_all_rij)
        _plot_completer.setCaseSensitivity(Qt.CaseInsensitive)
        _plot_completer.setFilterMode(Qt.MatchContains)
        _plot_completer.popup().setStyleSheet(
            f"background: {PANEL}; color: {FG}; border: 1px solid {BORDER};"
            f" selection-background-color: {ACCENT}; selection-color: {CRUST};"
        )
        self._plot_entry.setCompleter(_plot_completer)
        pb_v.addWidget(self._plot_entry)

        # X axis selector
        xax_h = QHBoxLayout(); xax_h.setSpacing(8)
        xax_lbl = QLabel("X axis:")
        xax_lbl.setFont(FONT_SMALL)
        xax_lbl.setStyleSheet(f"color: {FG_DIM};")
        xax_h.addWidget(xax_lbl)
        self._rb_xindex = QRadioButton("Index")
        self._rb_xname  = QRadioButton("Element name")
        self._rb_xindex.setChecked(True)
        _xax_group = QButtonGroup(plot_box)
        for rb in (self._rb_xindex, self._rb_xname):
            rb.setFont(FONT_SMALL)
            rb.setStyleSheet(
                f"QRadioButton {{ color: {FG}; background: transparent; spacing: 5px; }}"
                f"QRadioButton::indicator {{ width:12px; height:12px; border:1px solid {BORDER};"
                f" border-radius:6px; background:{MANTLE}; }}"
                f"QRadioButton::indicator:checked {{ background:{ACCENT}; border-color:{ACCENT}; }}"
            )
            _xax_group.addButton(rb)
            xax_h.addWidget(rb)
        xax_h.addStretch()
        pb_v.addLayout(xax_h)

        self._btn_plot = QPushButton("Plot")
        self._btn_plot.setFont(FONT_BOLD)
        self._btn_plot.setStyleSheet(_BTN_PRIMARY_SS)
        self._btn_plot.setEnabled(False)
        self._btn_plot.clicked.connect(self._plot_r_elements)
        pb_v.addWidget(self._btn_plot)

        left_v.addStretch()

        # ── Right panel ───────────────────────────────────────────────────────
        right = QWidget()
        right.setStyleSheet("background: transparent;")
        right_v = QVBoxLayout(right)
        right_v.setContentsMargins(0, 0, 0, 0)
        right_v.setSpacing(6)
        root.addWidget(right, stretch=1)

        # Direction label
        self._dir_lbl = QLabel("Load a file and select elements to compute a transfer matrix.")
        self._dir_lbl.setFont(FONT_BOLD)
        self._dir_lbl.setStyleSheet(f"color: {FG_DIM};")
        self._dir_lbl.setWordWrap(True)
        right_v.addWidget(self._dir_lbl)

        # ── Horizontal split: matrix column | twiss column ────────────────────
        from PySide6.QtWidgets import QStackedWidget, QSplitter
        h_split = QSplitter(Qt.Horizontal)
        h_split.setStyleSheet(
            f"QSplitter::handle {{ background: {BORDER}; width: 2px; }}"
        )
        right_v.addWidget(h_split, stretch=1)

        # ── Left column: matrix stack + segment list ──────────────────────────
        left_col = QWidget(); left_col.setStyleSheet("background: transparent;")
        left_col_v = QVBoxLayout(left_col)
        left_col_v.setContentsMargins(0, 0, 0, 0)
        left_col_v.setSpacing(8)
        h_split.addWidget(left_col)

        # Stacked matrix display
        self._matrix_stack = QStackedWidget()
        self._matrix_stack.setStyleSheet("background: transparent;")
        left_col_v.addWidget(self._matrix_stack)

        # Page 0 — full FROM→TO result (single panel)
        page0 = QWidget(); page0.setStyleSheet("background: transparent;")
        p0_v  = QVBoxLayout(page0); p0_v.setContentsMargins(0,0,0,0); p0_v.setSpacing(0)
        self._panel_result = MatrixPanel("M(FROM → TO)  — Result")
        p0_v.addWidget(self._panel_result)
        self._matrix_stack.addWidget(page0)

        # Page 1 — element view: element matrix on top, cumulative below
        page1 = QWidget(); page1.setStyleSheet("background: transparent;")
        p1_v  = QVBoxLayout(page1); p1_v.setContentsMargins(0,0,0,0); p1_v.setSpacing(6)

        back_h = QHBoxLayout()
        self._btn_back = QPushButton("← Back to full result")
        self._btn_back.setFont(FONT_MAIN)
        self._btn_back.setStyleSheet(_BTN_SS)
        self._btn_back.clicked.connect(self._show_full_result)
        back_h.addWidget(self._btn_back)
        back_h.addStretch()
        self._elem_title_lbl = QLabel("")
        self._elem_title_lbl.setFont(FONT_BOLD)
        self._elem_title_lbl.setStyleSheet(f"color: {RAN_CLR};")
        back_h.addWidget(self._elem_title_lbl)
        p1_v.addLayout(back_h)

        elem_scroll = QScrollArea()
        elem_scroll.setWidgetResizable(True)
        elem_scroll.setStyleSheet(
            f"QScrollArea {{ background: transparent; border: none; }}" + _SCROLL_SS
        )
        elem_scroll_inner = QWidget()
        elem_scroll_inner.setStyleSheet("background: transparent;")
        elem_scroll_v = QVBoxLayout(elem_scroll_inner)
        elem_scroll_v.setContentsMargins(0, 0, 0, 0)
        elem_scroll_v.setSpacing(8)
        self._panel_elem   = MatrixPanel("Element matrix")
        self._panel_concat = MatrixPanel("Cumulative M(FROM → element)")
        elem_scroll_v.addWidget(self._panel_elem)
        elem_scroll_v.addWidget(self._panel_concat)
        elem_scroll_v.addStretch()
        elem_scroll.setWidget(elem_scroll_inner)
        p1_v.addWidget(elem_scroll)
        self._matrix_stack.addWidget(page1)
        self._matrix_stack.setCurrentIndex(0)

        # Segment list
        seg_box = self._make_group("Segment Elements", left_col_v)
        seg_box_v = QVBoxLayout(seg_box)
        seg_box_v.setContentsMargins(6, 6, 6, 6)
        seg_box_v.setSpacing(4)

        filter_h = QHBoxLayout(); filter_h.setSpacing(6)
        filter_lbl = QLabel("Filter:")
        filter_lbl.setFont(FONT_SMALL)
        filter_lbl.setStyleSheet(f"color: {FG_DIM};")
        filter_h.addWidget(filter_lbl)
        self._seg_filter = QLineEdit()
        self._seg_filter.setFont(FONT_MONO)
        self._seg_filter.setStyleSheet(_ENTRY_SS)
        self._seg_filter.setPlaceholderText("e.g. MQA* or IPM*")
        self._seg_filter.setFixedHeight(26)
        self._seg_filter.textChanged.connect(self._apply_seg_filter)
        filter_h.addWidget(self._seg_filter, stretch=1)
        btn_clear_f = QPushButton("✕")
        btn_clear_f.setFixedSize(26, 26)
        btn_clear_f.setStyleSheet(
            f"QPushButton {{ background: {PANEL}; color: {FG_DIM}; border: 1px solid {BORDER};"
            f" border-radius: 4px; }} QPushButton:hover {{ color: {ACCENT}; }}"
        )
        btn_clear_f.clicked.connect(self._seg_filter.clear)
        filter_h.addWidget(btn_clear_f)
        seg_box_v.addLayout(filter_h)

        seg_scroll = QScrollArea()
        seg_scroll.setWidgetResizable(True)
        seg_scroll.setStyleSheet(
            f"QScrollArea {{ background: {MANTLE}; border: none; }}" + _SCROLL_SS
        )
        seg_scroll.setMinimumHeight(160)
        self._seg_inner = QWidget()
        self._seg_inner.setStyleSheet(f"background: {MANTLE};")
        self._seg_layout = QVBoxLayout(self._seg_inner)
        self._seg_layout.setContentsMargins(4, 4, 4, 4)
        self._seg_layout.setSpacing(1)
        self._seg_layout.addStretch()
        seg_scroll.setWidget(self._seg_inner)
        seg_box_v.addWidget(seg_scroll)

        # ── Right column: Twiss & Dispersion panel ────────────────────────────
        right_col = QWidget(); right_col.setStyleSheet("background: transparent;")
        right_col.setMinimumWidth(320)
        right_col_v = QVBoxLayout(right_col)
        right_col_v.setContentsMargins(0, 0, 0, 0)
        right_col_v.setSpacing(8)
        h_split.addWidget(right_col)
        h_split.setSizes([700, 360])

        self._twiss_panel = TwissPanel()
        right_col_v.addWidget(self._twiss_panel)
        right_col_v.addStretch()

    # ── Helper: group box ─────────────────────────────────────────────────────
    def _make_group(self, title, parent_layout):
        """
        Create a titled group frame, add it to parent_layout, and return
        the inner content widget for the caller to populate with a layout.
        The outer QFrame is owned by parent_layout so it won't be GC'd.
        """
        box = QFrame()
        box.setStyleSheet(
            f"QFrame {{ background: {PANEL}; border: 1px solid {BORDER}; border-radius: 8px; }}"
        )
        hdr = QLabel(title)
        hdr.setFont(FONT_SEC)
        hdr.setStyleSheet(
            f"color: {ACCENT2}; background: transparent; border: none; padding: 6px 10px 2px 10px;"
        )
        v = QVBoxLayout(box)
        v.setContentsMargins(0, 0, 0, 0)
        v.setSpacing(0)
        v.addWidget(hdr)
        sep = QFrame()
        sep.setFrameShape(QFrame.HLine)
        sep.setStyleSheet(f"background: {BORDER}; border: none;")
        sep.setFixedHeight(1)
        v.addWidget(sep)
        inner = QWidget()
        inner.setStyleSheet("background: transparent;")
        v.addWidget(inner)
        # Add the outer frame to the parent layout — keeps it alive
        parent_layout.addWidget(box)
        return inner

    # ── File loading ──────────────────────────────────────────────────────────
    def _load_file(self):
        dlg = QFileDialog(self, "Open ELEGANT matrix print file", "",
                          "Matrix print files (*.mpr);;All files (*)")
        dlg.setStyleSheet(f"""
            QFileDialog, QFileDialog * {{ background: {MANTLE}; color: {FG}; }}
            QFileDialog QListView, QFileDialog QTreeView {{
                background: {PANEL}; color: {FG}; border: 1px solid {BORDER};
            }}
            QFileDialog QListView::item:selected, QFileDialog QTreeView::item:selected {{
                background: {ACCENT}; color: {CRUST};
            }}
            QFileDialog QLineEdit {{ background: {PANEL}; color: {FG};
                border: 1px solid {BORDER}; border-radius: 4px; padding: 2px 6px; }}
            QFileDialog QPushButton {{ background: {PANEL}; color: {ACCENT};
                border: 1px solid {BORDER}; border-radius: 4px; padding: 4px 10px; }}
            QFileDialog QPushButton:hover {{ background: {SURFACE2}; }}
            QFileDialog QComboBox {{ background: {PANEL}; color: {FG};
                border: 1px solid {BORDER}; border-radius: 4px; padding: 2px 6px; }}
            QFileDialog QComboBox QAbstractItemView {{ background: {PANEL}; color: {FG}; }}
            QFileDialog QLabel {{ color: {FG}; background: transparent; }}
            QFileDialog QSplitter {{ background: {MANTLE}; }}
            QFileDialog QSideBar {{ background: {MANTLE}; color: {FG}; }}
        """)
        if dlg.exec() != QFileDialog.Accepted:
            return
        selected = dlg.selectedFiles()
        if not selected:
            return
        path = selected[0]
        self._filepath = path
        self._file_lbl.setText(Path(path).name)
        self._file_lbl.setStyleSheet(f"color: {WARN};")
        self._info_lbl.setText("Parsing…")
        self._btn_load.setEnabled(False)
        self._btn_compute.setEnabled(False)
        self._btn_swap.setEnabled(False)

        # Run parser in background thread
        self._thread = QThread()
        self._worker = ParseWorker(path)
        self._worker.moveToThread(self._thread)
        self._thread.started.connect(self._worker.run)
        self._worker.finished.connect(self._on_parse_done)
        self._worker.error.connect(self._on_parse_error)
        self._worker.finished.connect(self._thread.quit)
        self._worker.error.connect(self._thread.quit)
        self._thread.start()

    def _on_parse_done(self, data):
        self._data = data
        names = [e['name'] for e in data['elements']]
        self._entry_from.set_names(names)
        self._entry_to.set_names(names)

        n = len(names)
        ln = data.get('line_name', '?')
        self._file_lbl.setStyleSheet(f"color: {SUCCESS};")
        self._info_lbl.setText(
            f"Line: {ln}   |   {n} elements parsed"
        )
        self._info_lbl.setStyleSheet(f"color: {SUCCESS};")
        self._btn_load.setEnabled(True)
        self._btn_compute.setEnabled(True)
        self._btn_swap.setEnabled(True)

    def _on_parse_error(self, msg):
        self._btn_load.setEnabled(True)
        self._info_lbl.setText(f"Error: {msg}")
        self._info_lbl.setStyleSheet(f"color: {ERROR};")

    # ── Compute ───────────────────────────────────────────────────────────────
    def _compute(self):
        if self._data is None:
            return

        name_from = self._entry_from.text()
        name_to   = self._entry_to.text()

        if not name_from or not name_to:
            self._set_status("Enter both FROM and TO element names.", ERROR)
            return

        try:
            result = compute_transfer_matrix(self._data, name_from, name_to)
        except ValueError as e:
            self._set_status(str(e), ERROR)
            return

        # Display result matrix
        direction = "→" if result['forward'] else "← (reverse)"
        dir_label = (
            f"{'Forward' if result['forward'] else 'Reverse'}  "
            f"[{name_from}  {direction}  {name_to}]  "
            f"({abs(result['idx_to'] - result['idx_from'])} elements)"
        )
        self._dir_lbl.setText(dir_label)
        self._dir_lbl.setStyleSheet(
            f"color: {SUCCESS if result['forward'] else PEACH};"
        )

        self._panel_result.set_show_c(self._chk_show_c.isChecked())
        self._panel_result.display(
            result['R'], result['C'],
            det=result['det_R'],
            direction_label=dir_label,
        )
        self._last_result_R = result['R']
        # Update Twiss panel with full result matrix
        self._twiss_panel.set_matrix(result['R'], f"{name_from} → {name_to}")

        # Compute segment and populate element list
        try:
            self._seg_results = compute_segment_matrices(
                self._data, name_from, name_to
            )
            self._export_panel.btn_export.setEnabled(True)
            self._btn_plot.setEnabled(True)
        except ValueError as e:
            self._seg_results = None
            self._set_status(str(e), ERROR)
            return

        self._seg_filter.clear()
        self._populate_segment_list(name_from, name_to, self._seg_results)
        self._set_status(
            f"det(R) = {result['det_R']:+.10f}", SUCCESS
        )

    def _populate_segment_list(self, name_from, name_to, seg):
        # Clear old items
        while self._seg_layout.count() > 1:
            item = self._seg_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        for entry in seg:
            row = QWidget()
            row.setProperty('elem_name', entry['name'])
            row.setStyleSheet(
                f"background: {PANEL}; border-radius: 4px;"
                f" border: 1px solid {BORDER};"
            )
            rh = QHBoxLayout(row)
            rh.setContentsMargins(8, 3, 8, 3)
            rh.setSpacing(12)

            idx_lbl = QLabel(f"{entry['index']:4d}")
            idx_lbl.setFont(FONT_MONO)
            idx_lbl.setFixedWidth(40)
            idx_lbl.setStyleSheet(f"color: {FG_DIM}; border: none; background: transparent;")

            name_lbl = QLabel(entry['name'])
            name_lbl.setFont(FONT_MONO)
            name_lbl.setStyleSheet(f"color: {FG}; border: none; background: transparent;")

            det_lbl = QLabel(f"det={entry['det_R']:+.6f}")
            det_lbl.setFont(FONT_SMALL)
            det_color = SUCCESS if abs(entry['det_R'] - 1.0) < 1e-6 else WARN
            det_lbl.setStyleSheet(f"color: {det_color}; border: none; background: transparent;")

            # Click to fill FROM/TO
            view_btn = QPushButton("view")
            view_btn.setFont(FONT_SMALL)
            view_btn.setFixedWidth(46)
            view_btn.setStyleSheet(
                f"QPushButton {{ background: {SURFACE2}; color: {ACCENT};"
                f" border: 1px solid {BORDER}; border-radius: 4px; padding: 1px 4px; }}"
                f"QPushButton:hover {{ background: {ACCENT}; color: {CRUST}; }}"
            )
            view_btn.clicked.connect(
                lambda _, n=entry['name']: self._view_segment_element(n)
            )

            rh.addWidget(idx_lbl)
            rh.addWidget(name_lbl, stretch=1)
            rh.addWidget(det_lbl)
            rh.addWidget(view_btn)

            # Insert before the trailing stretch
            self._seg_layout.insertWidget(self._seg_layout.count() - 1, row)

    def _show_full_result(self):
        """Switch back to the full FROM→TO result panel."""
        self._matrix_stack.setCurrentIndex(0)
        # Restore Twiss panel to full result matrix if available
        if hasattr(self, '_last_result_R') and self._last_result_R is not None:
            name_from = self._entry_from.text()
            name_to   = self._entry_to.text()
            self._twiss_panel.set_matrix(self._last_result_R, f"{name_from} → {name_to}")

    def _apply_seg_filter(self, pattern=None):
        """Show/hide segment list rows based on wildcard pattern."""
        import fnmatch
        if pattern is None:
            pattern = self._seg_filter.text().strip()
        for i in range(self._seg_layout.count() - 1):
            item = self._seg_layout.itemAt(i)
            if item and item.widget():
                row = item.widget()
                name = row.property('elem_name') or ''
                if not pattern or fnmatch.fnmatch(name.upper(), pattern.upper()):
                    row.show()
                else:
                    row.hide()

    def _view_segment_element(self, elem_name):
        """Show element matrix and cumulative in main panel (page 1)."""
        if self._data is None or self._seg_results is None:
            return

        entry = next((e for e in self._seg_results if e['name'] == elem_name), None)
        if entry is None:
            return

        show_c    = self._chk_show_c.isChecked()
        name_from = self._entry_from.text()

        det_elem   = float(np.linalg.det(entry['elem_R']))
        det_concat = float(np.linalg.det(entry['R']))

        self._elem_title_lbl.setText(f"{elem_name}  (index {entry['index']})")

        self._panel_elem.set_show_c(show_c)
        self._panel_elem._text.setPlainText(
            format_matrix_display(entry['elem_R'], entry['elem_C'], include_c=show_c)
        )
        self._panel_elem._det_lbl.setText(f"det(R) = {det_elem:+.10f}  [{elem_name} alone]")
        color = SUCCESS if abs(det_elem - 1.0) < 1e-6 else WARN
        self._panel_elem._det_lbl.setStyleSheet(f"color: {color}; border: none;")
        self._panel_elem.setTitle(f"Element matrix  [{elem_name}]")

        self._panel_concat.set_show_c(show_c)
        self._panel_concat._text.setPlainText(
            format_matrix_display(entry['R'], entry['C'], include_c=show_c)
        )
        self._panel_concat._det_lbl.setText(f"det(R) = {det_concat:+.10f}  [{name_from} → {elem_name}]")
        color2 = SUCCESS if abs(det_concat - 1.0) < 1e-6 else WARN
        self._panel_concat._det_lbl.setStyleSheet(f"color: {color2}; border: none;")
        self._panel_concat.setTitle(f"Cumulative  M({name_from} → {elem_name})")

        self._matrix_stack.setCurrentIndex(1)
        # Update Twiss panel with this element's cumulative matrix
        self._twiss_panel.set_matrix(entry['R'], elem_name)

    # ── Swap ──────────────────────────────────────────────────────────────────
    def _swap_elements(self):
        a = self._entry_from.text()
        b = self._entry_to.text()
        self._entry_from.setText(b)
        self._entry_to.setText(a)

    # ── Show C toggle ─────────────────────────────────────────────────────────
    def _on_show_c_toggled(self, checked):
        self._panel_result.set_show_c(checked)
        # Re-render if we have data
        if self._data and self._entry_from.text() and self._entry_to.text():
            self._compute()

    # ── Export ────────────────────────────────────────────────────────────────
    def _export(self):
        if not self._seg_results or self._data is None:
            return

        name_from = self._entry_from.text()
        name_to   = self._entry_to.text()
        fmt       = self._export_panel.fmt
        ext       = ".csv" if fmt == 'csv' else ".txt"

        default_name = f"RanTM_{name_from}_to_{name_to}{ext}"
        path, _ = QFileDialog.getSaveFileName(
            self, "Save export", default_name,
            f"{'CSV files (*.csv)' if fmt == 'csv' else 'Text files (*.txt)'};;All files (*)"
        )
        if not path:
            return

        try:
            export_segment(
                filepath=path,
                segment_results=self._seg_results,
                name_from=name_from,
                name_to=name_to,
                mpr_data=self._data,
                include_element_matrix=self._export_panel.include_element,
                include_concat_matrix=self._export_panel.include_concat,
                include_c_vector=self._export_panel.include_c,
                fmt=fmt,
            )
            self._set_status(f"Exported → {Path(path).name}", SUCCESS)
        except Exception as e:
            QMessageBox.critical(self, "Export error", str(e))

    # ── Plot R elements ───────────────────────────────────────────────────────
    def _plot_r_elements(self):
        if not self._seg_results:
            return

        raw = self._plot_entry.text().strip()
        if not raw:
            self._set_status("Enter R elements to plot (e.g. R12, R56).", WARN)
            return

        # Parse entries like R12, r34, R56
        import re
        tokens = [t.strip().upper() for t in re.split(r'[,\s]+', raw) if t.strip()]
        valid  = []
        for t in tokens:
            m = re.match(r'^R([1-6])([1-6])$', t)
            if m:
                valid.append((t, int(m.group(1)) - 1, int(m.group(2)) - 1))
            else:
                self._set_status(f"Invalid element: {t}. Use R11–R66.", ERROR)
                return

        if not valid:
            return

        use_name = self._rb_xname.isChecked()
        name_from = self._entry_from.text()
        name_to   = self._entry_to.text()

        # Build x axis — for names, append index to disambiguate duplicates
        x_vals = []
        seen   = {}
        y_data = {label: [] for label, _, _ in valid}
        for k, entry in enumerate(self._seg_results):
            if use_name:
                n = entry['name']
                if n in seen:
                    seen[n] += 1
                    x_vals.append(f"{n}#{seen[n]}")
                else:
                    seen[n] = 0
                    x_vals.append(n)
            else:
                x_vals.append(k)
            for label, ri, ci in valid:
                y_data[label].append(entry['R'][ri, ci])

        # Build Plotly figure
        try:
            import plotly.graph_objects as go
        except ImportError:
            self._set_status("plotly not installed.", ERROR)
            return

        fig = go.Figure()

        colors = [
            '#00e676', '#FDA769', '#FEC868', '#00bfa5',
            '#d62828', '#cba6f7', '#89b4fa', '#f38ba8',
        ]

        for idx2, (label, ri, ci) in enumerate(valid):
            fig.add_trace(go.Scatter(
                x=x_vals,
                y=y_data[label],
                mode='lines+markers',
                name=label,
                line=dict(color=colors[idx2 % len(colors)], width=2),
                marker=dict(size=5),
                hovertemplate=(
                    f"{label}<br>"
                    + ("Element: %{x}<br>" if use_name else "Index: %{x}<br>")
                    + "Value: %{y:.6e}<extra></extra>"
                ),
            ))

        x_title = "Element name" if use_name else "Element index"
        fig.update_layout(
            title=dict(
                text=f"R matrix elements  ·  {name_from} → {name_to}",
                x=0.5, xanchor='center',
                font=dict(color='#d4e8df', size=15)
            ),
            paper_bgcolor='#1a2f28',
            plot_bgcolor='#234038',
            font=dict(color='#d4e8df'),
            xaxis=dict(
                title=x_title,
                showgrid=True, gridcolor='#3a6b58', gridwidth=1,
                tickangle=-45 if use_name else 0,
                type='category' if use_name else None,
                categoryorder='array' if use_name else None,
                categoryarray=x_vals if use_name else None,
            ),
            yaxis=dict(
                title="R matrix value",
                showgrid=True, gridcolor='#3a6b58', gridwidth=1,
                zeroline=True, zerolinecolor='#5a8a70', zerolinewidth=1,
            ),
            legend=dict(
                bgcolor='#1f3a30', bordercolor='#3a6b58', borderwidth=1,
                font=dict(color='#d4e8df'),
            ),
            hovermode='x unified',
        )

        import tempfile, webbrowser
        with tempfile.NamedTemporaryFile(suffix='.html', delete=False, mode='w') as f:
            fig.write_html(f.name)
            webbrowser.open(f'file://{f.name}')

        self._set_status(f"Plot opened in browser.", SUCCESS)

    # ── Status ────────────────────────────────────────────────────────────────
    def _set_status(self, msg, color=None):
        self._status_lbl.setText(msg)
        c = color or FG_DIM
        self._status_lbl.setStyleSheet(f"color: {c};")


# ── Entry point ───────────────────────────────────────────────────────────────
def main():
    app = QApplication(sys.argv)
    app.setApplicationName("RanTM")
    app.setStyleSheet(APP_SS)
    win = TMMainWindow()
    win.show()
    sys.exit(app.exec())


if __name__ == "__main__":
    main()
