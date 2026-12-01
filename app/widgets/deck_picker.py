"""The Custom flashcard deck: a picker dialog and the saved selection.

    ids = load_selection()          # set of card ids, or None if the user never saved one
    save_selection(ids)
    dlg = DeckPicker(cards, selected=ids)
    if dlg.exec():
        save_selection(dlg.selected())

Cards outside the user's level are shown dimmed and can't be toggled, but whatever was
saved for them is kept, so switching level back brings them back into the deck.

The last group, "My cards", holds the user's own cards (app/user_cards.py), with
+ New card / Edit / Delete. Those changes are saved at once, even if the picker is
cancelled; only the deck selection waits for OK.
"""
from PySide6.QtCore import Qt, QSettings
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QHBoxLayout, QLabel, QMessageBox,
                               QPushButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout)

from app import level, user_cards
from app.content import store
from app.widgets.card_editor import CardEditor

KEY = "flashcards/custom"
MY_CARDS = "My cards"
CATEGORIES = [("derivatives", "Derivatives"), ("integrals", "Integrals"), ("trig", "Trig"),
              ("series", "Series"), (user_cards.CATEGORY, MY_CARDS)]
ID_ROLE = Qt.UserRole


def _settings():
    """Replaced in tests (tests/conftest.py) so they never touch the real settings."""
    return QSettings("CalcLearningApp", "CalcLearningApp")


def load_selection(valid_ids=None):
    """The saved card ids (minus any that no longer exist), or None if nothing was saved."""
    s = _settings()
    if not s.contains(KEY):
        return None
    ids = s.value(KEY, [])
    if isinstance(ids, str):            # QSettings hands back a lone string for 1-item lists
        ids = [ids] if ids else []
    if valid_ids is None:
        valid_ids = set(store().topics_by_id) | {c["id"] for c in user_cards.load()}
    return {i for i in ids if i in valid_ids}


def save_selection(ids):
    s = _settings()
    s.setValue(KEY, sorted(ids))
    s.sync()


class DeckPicker(QDialog):
    def __init__(self, cards, selected=None, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Custom deck")
        self.setModal(True)
        self.resize(560, 640)
        selected = set(selected or ())

        col = QVBoxLayout(self)
        col.setContentsMargins(28, 24, 28, 24)
        col.setSpacing(14)
        heading = QLabel("Choose the cards in your Custom deck")
        heading.setObjectName("dialogHeading")
        note = QLabel("Your choice is saved. Dimmed cards are outside your level; "
                      "they stay as they are and come back if you change level.")
        note.setObjectName("hint")
        note.setWordWrap(True)
        col.addWidget(heading)
        col.addWidget(note)

        top = QHBoxLayout()
        self.all_btn = QPushButton("All")
        self.none_btn = QPushButton("None")
        self.count = QLabel()
        self.count.setObjectName("hint")
        top.addWidget(self.all_btn)
        top.addWidget(self.none_btn)
        top.addStretch()
        top.addWidget(self.count)
        col.addLayout(top)

        self.tree = QTreeWidget()
        self.tree.setObjectName("deckTree")            # checkbox style in app/styles.py
        self.tree.setHeaderHidden(True)
        col.addWidget(self.tree, 1)

        mine = QHBoxLayout()
        self.new_btn = QPushButton("+ New card")
        self.edit_card_btn = QPushButton("Edit")
        self.delete_btn = QPushButton("Delete")
        mine.addWidget(self.new_btn)
        mine.addWidget(self.edit_card_btn)
        mine.addWidget(self.delete_btn)
        mine.addStretch()
        col.addLayout(mine)

        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.ok_btn = self.buttons.button(QDialogButtonBox.Ok)
        self.ok_btn.setObjectName("primaryBtn")   # the main action (accent fill)
        col.addWidget(self.buttons)

        self._builtin = [c for c in cards if not user_cards.is_user_card(c)]
        self._leaves = []
        self._fill(self._builtin + user_cards.load(), selected)

        self.tree.itemChanged.connect(self._on_changed)
        self.tree.currentItemChanged.connect(lambda *_: self._update_card_buttons())
        self.new_btn.clicked.connect(self._new_card)
        self.edit_card_btn.clicked.connect(self._edit_card)
        self.delete_btn.clicked.connect(self._delete_card)
        self.all_btn.clicked.connect(lambda: self._set_all(Qt.Checked))
        self.none_btn.clicked.connect(lambda: self._set_all(Qt.Unchecked))
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        self._refresh()
        self._update_card_buttons()

    # --- building ---
    @staticmethod
    def _unit(card):
        if user_cards.is_user_card(card):
            return MY_CARDS
        return store().card_unit(card)

    def _fill(self, cards, selected):
        """(Re)build the tree from `cards`, checking the ids in `selected`."""
        self.tree.blockSignals(True)
        self.tree.clear()
        self._leaves = []
        self._cards = {c["id"]: c for c in cards}
        units = {}                                     # (category, unit) -> item
        cats = {}
        for key, label in CATEGORIES:
            if key == user_cards.CATEGORY or any(c.get("category") == key for c in cards):
                cats[key] = self._group(self.tree.invisibleRootItem(), label)
                units[(key, label)] = cats[key]         # a unit named like its category adds no level
        order = store().units                          # outline order; a category's own cards first
        def sort_key(c):
            unit = self._unit(c)
            own = unit == dict(CATEGORIES).get(c.get("category"))
            return (not own, order.index(unit) if unit in order else len(order))
        for c in sorted(cards, key=sort_key):          # stable: cards keep their file order
            parent = cats.get(c.get("category"))
            if parent is None:
                continue
            unit = self._unit(c)
            if (c["category"], unit) not in units:
                units[(c["category"], unit)] = self._group(parent, unit)
            item = QTreeWidgetItem(units[(c["category"], unit)])
            lvl = c.get("level", "calc1")
            playable = user_cards.is_user_card(c) or level.includes(lvl)
            item.setText(0, c["name"] if playable else f"{c['name']}  ({level.label(lvl)})")
            item.setData(0, ID_ROLE, c["id"])
            flags = Qt.ItemIsUserCheckable | (Qt.ItemIsEnabled if playable else Qt.NoItemFlags)
            item.setFlags(flags)
            item.setCheckState(0, Qt.Checked if c["id"] in selected else Qt.Unchecked)
            self._leaves.append(item)
        mine = cats[user_cards.CATEGORY]
        if not mine.childCount():
            hint = QTreeWidgetItem(mine)
            hint.setText(0, "No cards of your own yet. Press + New card.")
            hint.setFlags(Qt.NoItemFlags)
        self.tree.expandToDepth(0)                     # categories open, units closed
        self.tree.blockSignals(False)

    def _group(self, parent, text):
        item = QTreeWidgetItem(parent)
        item.setText(0, text)
        item.setFlags(Qt.ItemIsUserCheckable | Qt.ItemIsEnabled)
        item.setCheckState(0, Qt.Unchecked)
        return item

    # --- checking ---
    @staticmethod
    def _playable(item):
        return bool(item.flags() & Qt.ItemIsEnabled)

    def _leaves_under(self, item):
        if item.childCount() == 0:
            return [item]
        return [leaf for i in range(item.childCount()) for leaf in self._leaves_under(item.child(i))]

    def _on_changed(self, item, _column):
        if item.childCount():                          # a group: check/uncheck what it holds
            state = item.checkState(0)
            if state != Qt.PartiallyChecked:
                self.tree.blockSignals(True)
                for leaf in self._leaves_under(item):
                    if self._playable(leaf):
                        leaf.setCheckState(0, state)
                self.tree.blockSignals(False)
        self._refresh()

    def _set_all(self, state):
        self.tree.blockSignals(True)
        for leaf in self._leaves:
            if self._playable(leaf):
                leaf.setCheckState(0, state)
        self.tree.blockSignals(False)
        self._refresh()

    def _refresh(self):
        """Group boxes follow the cards the user can toggle; a group with none is dimmed."""
        self.tree.blockSignals(True)
        root = self.tree.invisibleRootItem()
        stack = [root.child(i) for i in range(root.childCount())]
        while stack:
            group = stack.pop()
            if not group.childCount():
                continue
            stack.extend(group.child(i) for i in range(group.childCount()))
            leaves = [l for l in self._leaves_under(group) if self._playable(l)]
            if not leaves:
                group.setFlags(Qt.ItemIsUserCheckable)
                leaves = self._leaves_under(group)
            on = sum(l.checkState(0) == Qt.Checked for l in leaves)
            group.setCheckState(0, Qt.Checked if on == len(leaves) else
                                Qt.Unchecked if on == 0 else Qt.PartiallyChecked)
        self.tree.blockSignals(False)
        n = sum(l.checkState(0) == Qt.Checked for l in self._leaves if self._playable(l))
        self.count.setText(f"{n} card{'s' if n != 1 else ''} at your level")
        self.ok_btn.setEnabled(n > 0)

    # --- your own cards ---
    def _current_user_card(self):
        item = self.tree.currentItem()
        card = self._cards.get(item.data(0, ID_ROLE)) if item else None
        return card if card and user_cards.is_user_card(card) else None

    def _update_card_buttons(self):
        mine = self._current_user_card() is not None
        self.edit_card_btn.setEnabled(mine)
        self.delete_btn.setEnabled(mine)

    def _rebuild(self, selected, current_id=None):
        self._fill(self._builtin + user_cards.load(), selected)
        self._refresh()
        for leaf in self._leaves:
            if leaf.data(0, ID_ROLE) == current_id:
                self.tree.setCurrentItem(leaf)
                self.tree.scrollToItem(leaf)
        self._update_card_buttons()

    def _new_card(self):
        dlg = CardEditor(parent=self)
        if self._exec_dialog(dlg):
            card = user_cards.add(*dlg.values())
            self._rebuild(self.selected() | {card["id"]}, card["id"])   # new cards start checked

    def _edit_card(self):
        card = self._current_user_card()
        if card is None:
            return
        dlg = CardEditor(card, parent=self)
        if self._exec_dialog(dlg):
            user_cards.update(card["id"], *dlg.values())
            self._rebuild(self.selected(), card["id"])

    def _delete_card(self):
        card = self._current_user_card()
        if card is None or not self._confirm_delete(card):
            return
        user_cards.delete(card["id"])
        self._rebuild(self.selected() - {card["id"]})

    def _exec_dialog(self, dlg):         # replaced in tests, which can't click a modal dialog
        return dlg.exec()

    def _confirm_delete(self, card):     # replaced in tests
        answer = QMessageBox.question(
            self, "Delete card", f"Delete your card \u201c{card['name']}\u201d? This can't be undone.")
        return answer == QMessageBox.Yes

    def selected(self):
        """Every checked card id, including dimmed out-of-level ones."""
        return {l.data(0, ID_ROLE) for l in self._leaves if l.checkState(0) == Qt.Checked}


if __name__ == "__main__":      # python -m app.widgets.deck_picker
    import sys
    from PySide6.QtWidgets import QApplication
    from app.content import NON_CARD_SOURCES
    from app.styles import STYLESHEET
    app = QApplication(sys.argv)
    app.setStyleSheet(STYLESHEET)
    cards = [t for t in store().topics if t.get("source") not in NON_CARD_SOURCES]
    cards += user_cards.load()
    dlg = DeckPicker(cards, selected=load_selection() or set())
    if dlg.exec():
        print(sorted(dlg.selected()))
