"""A row of math symbol buttons plus a "More ▾" dropdown with every symbol, grouped.

    bar = SymbolBar()
    bar.chosen.connect(lambda symbol: ...)     # an app.math_symbols.Symbol
    bar.set_templates_enabled(False)           # e.g. while a plain-text field has the cursor

The buttons never take keyboard focus, so the text field keeps its cursor while you click.
"""
from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QGridLayout, QHBoxLayout, QLabel, QMenu, QPushButton,
                               QToolButton, QVBoxLayout, QWidget, QWidgetAction)

from app.math_symbols import GROUPS, QUICK

MENU_COLUMNS = 8


class SymbolBar(QWidget):
    chosen = Signal(object)            # a Symbol

    def __init__(self, parent=None):
        super().__init__(parent)
        self._template_buttons = []

        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(4)
        label = QLabel("Insert:")
        label.setObjectName("hint")
        row.addWidget(label)
        for symbol in QUICK:
            row.addWidget(self._button(symbol))

        self.more_btn = QToolButton()
        self.more_btn.setText("More ▾")
        self.more_btn.setObjectName("symbolMore")
        self.more_btn.setFocusPolicy(Qt.NoFocus)
        self.more_btn.setPopupMode(QToolButton.InstantPopup)
        self.menu = QMenu(self.more_btn)
        action = QWidgetAction(self.menu)
        action.setDefaultWidget(self._all_symbols())
        self.menu.addAction(action)
        self.more_btn.setMenu(self.menu)
        row.addWidget(self.more_btn)
        row.addStretch()

    def _button(self, symbol, close_menu=False):
        b = QPushButton(symbol.text)
        b.setObjectName("symbolBtn")                  # small square style in app/styles.py
        b.setToolTip(symbol.name)
        b.setFocusPolicy(Qt.NoFocus)                  # keep the cursor in the text field
        b.setCursor(Qt.PointingHandCursor)
        b.clicked.connect(lambda _=False, s=symbol: self._choose(s, close_menu))
        if symbol.template:
            self._template_buttons.append(b)
        return b

    def _all_symbols(self):
        panel = QWidget()
        col = QVBoxLayout(panel)
        col.setContentsMargins(10, 8, 10, 10)
        col.setSpacing(4)
        for title, symbols in GROUPS:
            heading = QLabel(title)
            heading.setObjectName("hint")
            col.addWidget(heading)
            grid = QGridLayout()
            grid.setSpacing(4)
            for i, symbol in enumerate(symbols):
                grid.addWidget(self._button(symbol, close_menu=True), i // MENU_COLUMNS, i % MENU_COLUMNS)
            col.addLayout(grid)
        return panel

    def _choose(self, symbol, close_menu):
        if close_menu:
            self.menu.close()
        self.chosen.emit(symbol)

    def set_templates_enabled(self, enabled):
        """Templates (fraction, power, …) only make sense in a math answer."""
        for b in self._template_buttons:
            b.setEnabled(enabled)
            b.setToolTip(b.toolTip().split("  (")[0] + ("" if enabled else "  (math answers only)"))
