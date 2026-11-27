from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QWidget, QVBoxLayout, QTreeWidget, QTreeWidgetItem

from app.content import load_outline, iter_leaves, lesson_exists


class LessonSidebar(QWidget):
    """The Learn outline tree. Searching lives in the nav bar (app/widgets/search_bar.py)."""
    lesson_selected = Signal(str)                  # emits a lesson id

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setMinimumWidth(180)
        self._outline = load_outline()
        self._current_id = None

        self.tree = QTreeWidget()
        self.tree.setHeaderHidden(True)
        self.tree.setIndentation(14)                   # Qt's default 20 cut off long titles
        self.tree.setTextElideMode(Qt.ElideRight)
        self.tree.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        layout = QVBoxLayout(self)
        layout.addWidget(self.tree)

        self.tree.currentItemChanged.connect(self._on_item_changed)
        self.tree.itemClicked.connect(self._toggle_group)
        self._rebuild()

    # --- building the tree ---
    def _add_nodes(self, parent, nodes):
        current = None
        for n in nodes:
            item = QTreeWidgetItem(parent, [n["title"]])
            item.setToolTip(0, n["title"])
            if "children" in n:
                item.setFlags(Qt.ItemIsEnabled)            # group: not selectable
                found = self._add_nodes(item, n["children"])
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
        """The first lesson in the outline that has been written."""
        return next(leaf["lesson"] for leaf in iter_leaves(self._outline)
                    if lesson_exists(leaf["lesson"]))
