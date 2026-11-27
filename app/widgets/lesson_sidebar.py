from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import (QWidget, QVBoxLayout, QLineEdit,
                               QTreeWidget, QTreeWidgetItem)

from app.content import load_all, load_outline, load_lesson, iter_leaves, lesson_exists


class LessonSidebar(QWidget):
    lesson_selected = Signal(str)                  # emits a lesson id

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(180)
        self._outline = load_outline()
        self._current_id = None

        # per-lesson search text: lesson title + names of the Topics inside it
        names = {t["id"]: t["name"] for t in load_all()}
        self._search_text = {}
        for leaf in iter_leaves(self._outline):
            parts = [leaf["title"]]
            for b in load_lesson(leaf["lesson"])["blocks"]:
                if b["type"] == "topic":
                    parts.append(names.get(b["id"], ""))
            self._search_text[leaf["lesson"]] = " ".join(parts).lower()

        self.search_box = QLineEdit()
        self.search_box.setPlaceholderText("Search lessons...")
        self.search_box.setClearButtonEnabled(True)
        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(14)                   # Qt's default 20 cut off long titles
        self.tree.setTextElideMode(Qt.ElideRight)
        self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        layout = QVBoxLayout(self)
        layout.addWidget(self.search_box)
        layout.addWidget(self.tree)

        self.search_box.textChanged.connect(self._rebuild)
        self.tree.currentItemChanged.connect(self._on_item_changed)
        self.tree.itemClicked.connect(self._toggle_group)
        self._rebuild()

    # --- building the tree ---
    def _matches(self, node, q):
        if not q:
            return True
        if "children" in node:
            return any(self._matches(c, q) for c in node["children"])
        return q in self._search_text[node["lesson"]]

    def _add_nodes(self, parent, nodes, q):
        current = None
        for n in nodes:
            if not self._matches(n, q):
                continue
            item = QTreeWidgetItem(parent, [n["title"]])
            item.setToolTip(0, n["title"])
            if "children" in n:
                item.setFlags(Qt.ItemIsEnabled)            # group: not selectable
                found = self._add_nodes(item, n["children"], q)
                current = current or found
            elif not lesson_exists(n["lesson"]):           # planned but not written yet
                item.setText(0, f"{n['title']} (soon)")
                item.setToolTip(0, f"{n['title']}: coming soon")
                item.setFlags(Qt.NoItemFlags)              # greyed out, can't be selected
            else:
                item.setData(0, Qt.UserRole, n["lesson"])
                if n["lesson"] == self._current_id:
                    current = item
        return current

    def _rebuild(self, query="", expand_current=True):
        q = query.strip().lower()
        self.tree.blockSignals(True)
        self.tree.clear()
        current = self._add_nodes(self.tree, self._outline, q)
        if q:
            self.tree.expandAll()
        if current is not None and (expand_current or q):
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
        self.search_box.blockSignals(True)
        self.search_box.clear()
        self.search_box.blockSignals(False)
        self._rebuild("", expand)

    def first_lesson_id(self):
        """The first lesson in the outline that has been written."""
        return next(leaf["lesson"] for leaf in iter_leaves(self._outline)
                    if lesson_exists(leaf["lesson"]))