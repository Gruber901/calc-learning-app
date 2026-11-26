from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout,
                               QPushButton, QLabel, QButtonGroup)
from app import content
from PySide6.QtGui import QShortcut, QKeySequence
import random

from app.widgets.flip_card import FlipCard

# (button label, value of "category" in the JSON; None = no filter)
DECKS = [("Derivatives", "derivatives"), ("Integrals", "integrals"),
         ("Trig", "trig"), ("All", None)]

EXCLUDED_SOURCES = {"unit1_foundations", "unit2_unit_circle", "extra_rules"}   # not used as flashcards

ALMOST_GAP = 3   # "Almost" cards come back this many cards later


class FlashcardsScreen(QWidget):
    info_requested = Signal(str)   # carries the topic id, e.g. "product-rule"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._all_topics = [t for t in content.load_all()
                    if t.get("source") not in EXCLUDED_SOURCES]
        self._category = None
        self._topics = []
        self._queue = []
        self._history = []              # NEW: snapshots of the queue before each grade
        self._build_ui()
        self._apply_category()          # replaces self.start_session()

    # --- UI --------------------------------------------------------------
    def _build_ui(self):
        self.progress = QLabel()
        self.restart_btn = QPushButton("Restart")
        header = QHBoxLayout()
        header.addWidget(self.progress)
        header.addStretch()
        header.addWidget(self.restart_btn)

        self.card = FlipCard()

        self.back_btn = QPushButton("Back")          # NEW
        self.incorrect_btn = QPushButton("Incorrect")
        self.almost_btn = QPushButton("Almost")
        self.correct_btn = QPushButton("Correct")
        self.info_btn = QPushButton("Info")
        self.incorrect_btn.setObjectName("incorrectBtn")
        self.almost_btn.setObjectName("almostBtn")
        self.correct_btn.setObjectName("correctBtn")
        # back_btn and info_btn can share one style:
        self.back_btn.setObjectName("navBtn")
        self.info_btn.setObjectName("navBtn")
        row = QHBoxLayout()
        row.setSpacing(16)                      # NEW: gap between buttons (px)
        row.addStretch()
        for b in (self.back_btn, self.incorrect_btn, self.almost_btn,
                  self.correct_btn, self.info_btn):
            b.setMinimumSize(110, 48)           # NEW: width, height (px)
            row.addWidget(b)
        row.addStretch()

        self.deck_group = QButtonGroup(self)       # exclusive by default: one checked at a time
        deck_row = QHBoxLayout()
        for label, key in DECKS:
            b = QPushButton(label)
            b.setCheckable(True)
            b.setChecked(key is None)              # "All" starts selected
            b.setFocusPolicy(Qt.NoFocus)           # keeps Space/Enter shortcuts working
            self.deck_group.addButton(b)
            b.clicked.connect(lambda _=False, k=key: self._select_category(k))
            deck_row.addWidget(b)
        deck_row.addStretch()

        root = QVBoxLayout(self)
        root.addLayout(deck_row)
        root.addLayout(header)
        root.addWidget(self.card, stretch=1)
        root.addLayout(row)

        #self.card.flipped.connect(self._on_flipped)
        self.restart_btn.clicked.connect(lambda: self.start_session(self._topics))
        self.back_btn.clicked.connect(self._go_back)                    # NEW
        self.incorrect_btn.clicked.connect(lambda: self._grade("incorrect"))
        self.almost_btn.clicked.connect(lambda: self._grade("almost"))
        self.correct_btn.clicked.connect(lambda: self._grade("correct"))
        self.info_btn.clicked.connect(self._on_info)

        # Space/Enter would otherwise "click" whichever button has focus
        for b in (self.back_btn, self.incorrect_btn, self.almost_btn,
                  self.correct_btn, self.info_btn, self.restart_btn):
            b.setFocusPolicy(Qt.NoFocus)

        self._add_shortcut("Space", self.card.flip)
        self._add_shortcut("Left", self._go_back)                       # NEW
        for key in ("Right", "Return", "Enter"):          # Return = main key, Enter = keypad
            self._add_shortcut(key, self.correct_btn.click)

    # --- session logic ---------------------------------------------------
    def _select_category(self, key):
        self._category = key
        self._apply_category()

    def _apply_category(self):
        self.start_session([t for t in self._all_topics
                            if self._category is None or t.get("category") == self._category])

    def start_session(self, topics):          # no more content loading in here
        self._topics = topics
        self._queue = random.sample(topics, len(topics))
        self._history.clear()                 # NEW: a fresh session has nothing to go back to
        self._show_current()

    def _show_current(self):
        done = not self._queue
        self.info_btn.setEnabled(not done)
        self.back_btn.setEnabled(bool(self._history))    # NEW: only if there's something to undo
        self._set_grading(True)               # always locked until flipped
        if done:
            self.card.set_card("All done!", "", "You got every card correct.")
        else:
            t = self._queue[0]
            self.card.set_card(t["name"], t.get("formula", ""), t.get("explanation", ""), t.get("latex", ""), t.get("name_latex", ""))
        self._update_progress()

    def _grade(self, result):
        if not self._queue:
            return
        self._history.append(list(self._queue))   # NEW: snapshot BEFORE changing the queue
        card = self._queue.pop(0)
        if result == "incorrect":
            self._queue.append(card)                                 # back of the line
        elif result == "almost":
            self._queue.insert(min(ALMOST_GAP, len(self._queue)), card)  # a few cards later
        # "correct": do nothing, the card is gone
        self._show_current()

    def _go_back(self):                       # NEW
        if not self._history:
            return
        self._queue = self._history.pop()     # restore the queue exactly as it was
        self._show_current()                  # redraws and starts the card on its front

    def _on_info(self):
        if self._queue:
            self.info_requested.emit(self._queue[0]["id"])

    # --- helpers ---------------------------------------------------------
    def _set_grading(self, enabled):
        for b in (self.incorrect_btn, self.almost_btn, self.correct_btn):
            b.setEnabled(enabled)

    def _update_progress(self):
        total = len(self._topics)
        self.progress.setText(f"Mastered {total - len(self._queue)} / {total}")

    def _add_shortcut(self, key, fn):
        QShortcut(QKeySequence(key), self).activated.connect(fn)


if __name__ == "__main__":      # python -m app.screens.flashcards
    import sys
    from PySide6.QtWidgets import QApplication
    app = QApplication(sys.argv)
    sample = [
        {"id": "product-rule", "name": "Product Rule",
         "formula": "d/dx [f(x)g(x)] = f'(x)g(x) + f(x)g'(x)",
         "explanation": "Use when differentiating two functions multiplied together."},
        {"id": "power-rule", "name": "Power Rule",
         "formula": "d/dx [xⁿ] = n·xⁿ⁻¹",
         "explanation": "Bring the exponent down, then subtract one from it."},
    ]
    w = FlashcardsScreen()
    w.start_session(sample)
    w.info_requested.connect(lambda i: print("info for", i))
    w.resize(700, 500)
    w.show()
    sys.exit(app.exec())