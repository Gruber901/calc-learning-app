"""The Custom flashcard deck: a picker dialog and the saved selection.

    ids = load_selection()          # set of card ids, or None if the user never saved one
    save_selection(ids)
    dlg = DeckPicker(cards, selected=ids)
    if dlg.exec():
        save_selection(dlg.selected())

Cards outside the user's level are shown dimmed and can't be toggled, but whatever was
saved for them is kept, so switching level back brings them back into the deck.
"""
from PySide6.QtCore import Qt, QSettings
from PySide6.QtWidgets import (QDialog, QDialogButtonBox, QHBoxLayout, QLabel,
                               QPushButton, QTreeWidget, QTreeWidgetItem, QVBoxLayout)

from app import level
from app.content import store

KEY = "flashcards/custom"
CATEGORIES = [("derivatives", "Derivatives"), ("integrals", "Integrals"), ("trig", "Trig")]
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
        valid_ids = set(store().topics_by_id)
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

        self.buttons = QDialogButtonBox(QDialogButtonBox.Ok | QDialogButtonBox.Cancel)
        self.ok_btn = self.buttons.button(QDialogButtonBox.Ok)
        col.addWidget(self.buttons)

        self._leaves = []
        self._fill(cards, selected)
        self.tree.expandToDepth(0)                     # categories open, units closed

        self.tree.itemChanged.connect(self._on_changed)
        self.all_btn.clicked.connect(lambda: self._set_all(Qt.Checked))
        self.none_btn.clicked.connect(lambda: self._set_all(Qt.Unchecked))
        self.buttons.accepted.connect(self.accept)
        self.buttons.rejected.connect(self.reject)
        self._refresh()

    # --- building ---
    def _fill(self, cards, selected):
        units = {}                                     # (category, unit) -> item
        cats = {}
        for key, label in CATEGORIES:
            if any(c.get("category") == key for c in cards):
                cats[key] = self._group(self.tree.invisibleRootItem(), label)
                units[(key, label)] = cats[key]         # a unit named like its category adds no level
        order = store().units                          # outline order; a category's own cards first
        def sort_key(c):
            unit = store().card_unit(c)
            own = unit == dict(CATEGORIES).get(c.get("category"))
            return (not own, order.index(unit) if unit in order else len(order))
        for c in sorted(cards, key=sort_key):          # stable: cards keep their file order
            parent = cats.get(c.get("category"))
            if parent is None:
                continue
            unit = store().card_unit(c)
            if (c["category"], unit) not in units:
                units[(c["category"], unit)] = self._group(parent, unit)
            item = QTreeWidgetItem(units[(c["category"], unit)])
            lvl = c.get("level", "calc1")
            playable = level.includes(lvl)
            item.setText(0, c["name"] if playable else f"{c['name']}  ({level.label(lvl)})")
            item.setData(0, ID_ROLE, c["id"])
            flags = Qt.ItemIsUserCheckable | (Qt.ItemIsEnabled if playable else Qt.NoItemFlags)
            item.setFlags(flags)
            item.setCheckState(0, Qt.Checked if c["id"] in selected else Qt.Unchecked)
            self._leaves.append(item)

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
    dlg = DeckPicker(cards, selected=load_selection() or set())
    if dlg.exec():
        print(sorted(dlg.selected()))
