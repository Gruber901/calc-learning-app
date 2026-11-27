from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import QHeaderView, QWidget, QVBoxLayout, QTreeWidget, QTreeWidgetItem

from app import level
from app.content import load_outline, iter_leaves, lesson_exists, store
from app.styles import PALETTE

LEVEL_COL = 1          # tree column holding the "Calc 2" tag on out-of-level units


def node_levels(node):
    """The levels of every lesson under an outline node (a leaf gives one)."""
    leaves = [node] if "children" not in node else list(iter_leaves(node["children"]))
    return {store().level_of_lesson(leaf["lesson"]) for leaf in leaves if "lesson" in leaf}


def in_level(node):
    return any(level.includes(lvl) for lvl in node_levels(node))


class LessonSidebar(QWidget):
    """The Learn outline tree. Searching lives in the nav bar (app/widgets/search_bar.py).

    Units outside the user's level (app/level.py) go to the bottom of their group,
    greyed, collapsed and tagged e.g. "Calc 2" in a second column, but their lessons
    still open."""
    lesson_selected = Signal(str)                  # emits a lesson id

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(180)
        self._outline = load_outline()
        self._current_id = None

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setColumnCount(2)                    # title | level tag ("Calc 2")
        header = self.tree.header()
        header.setStretchLastSection(False)
        header.setSectionResizeMode(0, QHeaderView.Stretch)
        header.setSectionResizeMode(LEVEL_COL, QHeaderView.ResizeToContents)
        self.tree.setIndentation(14)                   # Qt's default 20 cut off long titles
        self.tree.setTextElideMode(Qt.ElideRight)
        self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        layout = QVBoxLayout(self)
        layout.addWidget(self.tree)

        self.tree.currentItemChanged.connect(self._on_item_changed)
        self.tree.itemClicked.connect(self._toggle_group)
        level.notifier().changed.connect(lambda _lvl: self._rebuild())
        self._rebuild()

    # --- building the tree ---
    def _add_nodes(self, parent, nodes, dimmed=False):
        current = None
        ordered = sorted(nodes, key=lambda n: not in_level(n))     # stable: in-level first
        for n in ordered:
            item = QTreeWidgetItem(parent, [n["title"]])
            item.setToolTip(0, n["title"])
            out = not in_level(n)
            if out and not dimmed:                         # label only the top out-of-level node
                levels = sorted(node_levels(n))
                tag = " / ".join(level.label(lvl) for lvl in levels)
                item.setText(LEVEL_COL, tag)               # own column, so eliding never hides it
                for col in (0, LEVEL_COL):
                    item.setToolTip(col, f"{n['title']}: {tag}, outside your level")
            else:
                item.setFirstColumnSpanned(True)           # untagged rows use the full width
            if out:
                for col in (0, LEVEL_COL):
                    item.setForeground(col, QColor(PALETTE["out_of_level"]))
                item.setData(0, Qt.UserRole + 1, True)     # marks it for tests/screenshots
            if "children" in n:
                item.setFlags(Qt.ItemIsEnabled)            # group: not selectable
                found = self._add_nodes(item, n["children"], dimmed or out)
                current = current or found
            elif not lesson_exists(n["lesson"]):           # planned but not written yet
                item.setText(0, f"{item.text(0)} (soon)")
                item.setToolTip(0, f"{n['title']}: coming soon")
                item.setFlags(Qt.NoItemFlags)              # greyed out, can't be selected
            else:
                item.setData(0, Qt.UserRole, n["lesson"])
                if n["lesson"] == self._current_id:
                    current = item
        return current

    def _rebuild(self, expand_current=True):
        self.tree.blockSignals(True)
        self.tree.clear()
        current = self._add_nodes(self.tree, self._outline)
        if current is not None and expand_current:
            self.tree.setCurrentItem(current)
            p = current.parent()
            while p is not None:                           # open every ancestor
                p.setExpanded(True)
                p = p.parent()
        self.tree.blockSignals(False)

    # --- events ---
    def _on_item_changed(self, current, previous):
        if current is None:
            return
        lesson_id = current.data(0, Qt.UserRole)
        if lesson_id is None:
            return
        self._current_id = lesson_id
        self.lesson_selected.emit(lesson_id)

    def _toggle_group(self, item, column):
        if item.data(0, Qt.UserRole) is None:              # group header
            item.setExpanded(not item.isExpanded())

    # --- called by LearnScreen ---
    def select_lesson(self, lesson_id, expand=True):
        self._current_id = lesson_id
        self._rebuild(expand)

    def first_lesson_id(self):
        """The first written lesson in the user's level (else the first written one)."""
        written = [leaf["lesson"] for leaf in iter_leaves(self._outline)
                   if lesson_exists(leaf["lesson"])]
        return next((l for l in written if level.includes(store().level_of_lesson(l))),
                    written[0])
