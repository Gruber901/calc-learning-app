from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QHBoxLayout,
                               QPushButton, QLabel, QButtonGroup)
from app import content, level, user_cards
from PySide6.QtGui import QShortcut, QKeySequence
import random

from app.widgets.flip_card import FlipCard
from app.widgets import deck_picker

CUSTOM = "custom"         # the deck the user picks card by card (app/widgets/deck_picker.py)
# (button label, value of "category" in the JSON; None = no filter; CUSTOM = picked cards)
DECKS = [("Derivatives", "derivatives"), ("Integrals", "integrals"),
         ("Trig", "trig"), ("Series", "series"), ("All", None), ("Custom", CUSTOM)]

EXCLUDED_SOURCES = content.NON_CARD_SOURCES        # not used as flashcards

ALMOST_GAP = 3   # "Almost" cards come back this many cards later


class FlashcardsScreen(QWidget):
    info_requested = Signal(str)   # carries the topic id, e.g. "product-rule"

    def __init__(self, parent=None):
        super().__init__(parent)
        self._builtin = [t for t in content.load_all()
                         if t.get("source") not in EXCLUDED_SOURCES]
        self._all_topics = self._builtin + user_cards.load()   # your own cards play in All and Custom
        self._category = None
        self._topics = []
        self._queue = []
        self._history = []              # (queue, missed) snapshots before each grade
        self._missed = set()            # ids graded Incorrect/Almost at least once this session
        self._revealed = False          # has the current card been flipped to its back yet?
        self._cards_changed = False     # did the last picker add/edit/delete your own cards?
        self._build_ui()
        self._apply_category()
        level.notifier().changed.connect(lambda _lvl: self._apply_category())

    # --- UI --------------------------------------------------------------
    def _build_ui(self):
        self.progress = QLabel()
        self.restart_btn = QPushButton("Restart")
        header = QHBoxLayout()
        header.addWidget(self.progress)
        header.addStretch()
        header.addWidget(self.restart_btn)

        self.card = FlipCard()

        self.back_btn = QPushButton("Back")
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
        row.setSpacing(16)                      # gap between buttons (px)
        row.addStretch()
        for b in (self.back_btn, self.incorrect_btn, self.almost_btn,
                  self.correct_btn, self.info_btn):
            b.setMinimumSize(110, 48)           # width, height (px)
            row.addWidget(b)
        row.addStretch()

        self.deck_group = QButtonGroup(self)       # exclusive by default: one checked at a time
        self.deck_buttons = {}                     # category key -> button
        deck_row = QHBoxLayout()
        for label, key in DECKS:
            b = QPushButton(label)
            b.setCheckable(True)
            b.setChecked(key is None)              # "All" starts selected
            b.setFocusPolicy(Qt.NoFocus)           # keeps Space/Enter shortcuts working
            self.deck_buttons[key] = b
            self.deck_group.addButton(b)
            b.clicked.connect(lambda _=False, k=key: self._select_category(k))
            deck_row.addWidget(b)
        self.edit_btn = QPushButton("Edit…")
        self.edit_btn.setObjectName("navBtn")
        self.edit_btn.setFocusPolicy(Qt.NoFocus)
        self.edit_btn.setVisible(False)                # only while Custom is selected
        self.edit_btn.clicked.connect(self._edit_custom)
        deck_row.addWidget(self.edit_btn)
        deck_row.addStretch()

        root = QVBoxLayout(self)
        root.addLayout(deck_row)
        root.addLayout(header)
        root.addWidget(self.card, stretch=1)
        root.addLayout(row)
        hint = QLabel("Space: flip    1: Incorrect    2: Almost    3 or →: Correct    ←: Back")
        hint.setObjectName("hint")
        hint.setAlignment(Qt.AlignCenter)
        root.addWidget(hint)

        self.restart_btn.clicked.connect(lambda: self.start_session(self._topics))
        self.back_btn.clicked.connect(self._go_back)
        self.incorrect_btn.clicked.connect(lambda: self._grade("incorrect"))
        self.almost_btn.clicked.connect(lambda: self._grade("almost"))
        self.correct_btn.clicked.connect(lambda: self._grade("correct"))
        self.info_btn.clicked.connect(self._on_info)

        # Space/Enter would otherwise "click" whichever button has focus
        for b in (self.back_btn, self.incorrect_btn, self.almost_btn,
                  self.correct_btn, self.info_btn, self.restart_btn):
            b.setFocusPolicy(Qt.NoFocus)

        self.card.turned.connect(self._on_turned)

        self._add_shortcut("Space", self.card.flip)
        self._add_shortcut("Left", self._go_back)
        self._add_shortcut("1", self.incorrect_btn.click)      # clicks do nothing while disabled
        self._add_shortcut("2", self.almost_btn.click)
        self._add_shortcut("3", self.correct_btn.click)
        for key in ("Right", "Return", "Enter"):          # Return = main key, Enter = keypad
            self._add_shortcut(key, self._flip_or_correct)

    # --- session logic ---------------------------------------------------
    def _select_category(self, key):
        if key == CUSTOM and deck_picker.load_selection() is None:
            if not self._run_picker():                 # cancelled: back to the previous deck
                self.deck_buttons[self._category].setChecked(True)
                if self._cards_changed:                # cards were added/edited before Cancel
                    self._apply_category()
                return
        self._category = key
        self._apply_category()

    def _edit_custom(self):
        if self._run_picker() or self._cards_changed:
            self._apply_category()

    def _run_picker(self):
        """Open the Custom deck picker; save and return True on OK. Your own cards may
        change in it even on Cancel, so they're reloaded either way (see _cards_changed)."""
        dlg = deck_picker.DeckPicker(self._builtin, deck_picker.load_selection(), self)
        ok = self._exec_dialog(dlg)
        if ok:
            deck_picker.save_selection(dlg.selected())
        mine = user_cards.load()
        self._cards_changed = mine != [t for t in self._all_topics if user_cards.is_user_card(t)]
        self._all_topics = self._builtin + mine
        return bool(ok)

    def _exec_dialog(self, dlg):         # replaced in tests, which can't click a modal dialog
        return dlg.exec()

    def _apply_category(self):
        """Start the chosen deck, keeping only cards in the user's level. Decks with no
        cards at this level are disabled (e.g. Derivatives at Calc 2)."""
        in_level = [t for t in self._all_topics
                    if user_cards.is_user_card(t) or level.includes(t.get("level", "calc1"))]
        for key, btn in self.deck_buttons.items():
            btn.setEnabled(key in (None, CUSTOM) or any(t.get("category") == key for t in in_level))
        if not self.deck_buttons[self._category].isEnabled():
            self._category = None
            self.deck_buttons[None].setChecked(True)
        self.edit_btn.setVisible(self._category == CUSTOM)
        if self._category == CUSTOM:
            picked = deck_picker.load_selection() or set()
            self.start_session([t for t in in_level if t["id"] in picked])   # may be empty
        else:
            self.start_session([t for t in in_level
                                if self._category is None or t.get("category") == self._category])

    def start_session(self, topics):
        self._topics = topics
        self._queue = random.sample(topics, len(topics))
        self._history.clear()                 # a fresh session has nothing to go back to
        self._missed.clear()
        self._show_current()

    def _show_current(self):
        done = not self._queue
        self.info_btn.setEnabled(not done and not user_cards.is_user_card(self._queue[0]))  # no lesson
        self.back_btn.setEnabled(bool(self._history))    # only if there's something to undo
        self._revealed = False
        self._set_grading(False)               # unlocked when the card is flipped
        if done and not self._topics:          # only Custom can be empty
            self.card.set_card("No cards in your Custom deck at this level.\n"
                               "Press Edit… to choose some.", "", "")
        elif done:
            total = len(self._topics)
            first_try = total - len(self._missed)
            self.card.set_card(f"Deck done!\n{total} cards, {first_try} right the first time.",
                               "", "Press Restart to go through the deck again.")
        else:
            t = self._queue[0]
            self.card.set_card(t["name"], t.get("formula", ""), t.get("explanation", ""), t.get("latex", ""), t.get("name_latex", ""))
        self._update_progress()

    def _grade(self, result):
        if not self._queue:
            return
        self._history.append((list(self._queue), set(self._missed)))   # snapshot BEFORE changing anything
        card = self._queue.pop(0)
        if result != "correct":
            self._missed.add(card["id"])
        if result == "incorrect":
            self._queue.append(card)                                 # back of the line
        elif result == "almost":
            self._queue.insert(min(ALMOST_GAP, len(self._queue)), card)  # a few cards later
        # "correct": do nothing, the card is gone
        self._show_current()

    def _go_back(self):
        if not self._history:
            return
        self._queue, self._missed = self._history.pop()   # restore exactly as it was
        self._show_current()                  # redraws and starts the card on its front

    def _on_info(self):
        if self._queue:
            self.info_requested.emit(self._queue[0]["id"])

    def _on_turned(self, to_back):
        if to_back and self._queue:          # seen the answer: grading allowed from now on
            self._revealed = True
            self._set_grading(True)

    def _flip_or_correct(self):
        """→ / Enter: show the answer first, then grade Correct on the next press."""
        if not self._queue:
            return
        if self._revealed:
            self.correct_btn.click()
        else:
            self.card.flip()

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