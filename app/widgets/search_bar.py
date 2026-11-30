"""Nav-bar search box with a ranked popup of lessons, sections, topics and graphs.

Typing waits 100 ms, then fills a frameless popup under the box. Up/Down move,
Enter opens the highlighted row, Esc closes. Choosing a row emits `hit_chosen`.
The index lives in `app/search.py`.
"""
from PySide6.QtCore import Qt, QTimer, Signal, QPoint, QEvent, QRect
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import (QLineEdit, QListWidget, QListWidgetItem, QFrame,
                               QVBoxLayout, QStyledItemDelegate, QStyle)

from app import level
from app.search import search, KIND_LABELS
from app.styles import PALETTE

DEBOUNCE_MS = 100
POPUP_WIDTH = 460
ROW_HEIGHT = 52
MAX_ROWS = 8           # popup grows to this many rows, then scrolls
HIT_ROLE = Qt.UserRole
_OWN_KEYS = (Qt.Key_Escape, Qt.Key_Up, Qt.Key_Down, Qt.Key_Return, Qt.Key_Enter,
             Qt.Key_Left, Qt.Key_Right, Qt.Key_Space)


class _HitDelegate(QStyledItemDelegate):
    """Title on top, grey subtitle under it, kind label on the right."""

    def sizeHint(self, option, index):
        size = super().sizeHint(option, index)
        size.setHeight(ROW_HEIGHT)
        return size

    def paint(self, painter, option, index):
        hit = index.data(HIT_ROLE)
        painter.save()
        painter.setRenderHint(QPainter.TextAntialiasing)
        selected = option.state & QStyle.State_Selected
        hovered = option.state & QStyle.State_MouseOver
        if selected or hovered:
            painter.fillRect(option.rect, QColor(PALETTE["accent"] if selected
                                                 else PALETTE["nav_hover"]))

        r = option.rect.adjusted(12, 4, -12, -4)
        base = QFont(option.font)

        kind_font = QFont(base)
        kind_font.setPixelSize(13)
        painter.setFont(kind_font)
        kind = KIND_LABELS.get(hit.kind, hit.kind)
        if not level.includes(hit.level):            # still searchable, but labeled
            kind = f"{level.label(hit.level)} · {kind}"
        kind_w = painter.fontMetrics().horizontalAdvance(kind) + 4
        painter.setPen(QColor(PALETTE["text"] if selected else PALETTE["text_muted"]))
        painter.drawText(QRect(r.right() - kind_w, r.top(), kind_w, r.height()),
                         Qt.AlignRight | Qt.AlignVCenter, kind)

        text_w = r.width() - kind_w - 12
        title_font = QFont(base)
        title_font.setPixelSize(16)
        painter.setFont(title_font)
        painter.setPen(QColor(PALETTE["text"]))
        title = painter.fontMetrics().elidedText(hit.title, Qt.ElideRight, text_w)
        painter.drawText(QRect(r.left(), r.top(), text_w, r.height() // 2 + 2),
                         Qt.AlignLeft | Qt.AlignVCenter, title)

        sub_font = QFont(base)
        sub_font.setPixelSize(13)
        painter.setFont(sub_font)
        painter.setPen(QColor(PALETTE["text"] if selected else PALETTE["text_muted"]))
        sub = painter.fontMetrics().elidedText(hit.subtitle, Qt.ElideRight, text_w)
        painter.drawText(QRect(r.left(), r.top() + r.height() // 2, text_w, r.height() // 2),
                         Qt.AlignLeft | Qt.AlignVCenter, sub)
        painter.restore()


class _ResultsPopup(QFrame):
    """Frameless popup holding the result list. Qt.Popup closes it on an outside click."""

    def __init__(self, owner):
        super().__init__(owner, Qt.Popup | Qt.FramelessWindowHint)
        self.setObjectName("searchPopup")
        self.setAttribute(Qt.WA_ShowWithoutActivating)
        self.list = QListWidget()
        self.list.setObjectName("searchResults")
        self.list.setItemDelegate(_HitDelegate(self.list))
        self.list.setMouseTracking(True)
        self.list.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.list.setFocusPolicy(Qt.NoFocus)
        self.list.setMinimumHeight(ROW_HEIGHT)     # its default minimum left a gap under one row
        layout = QVBoxLayout(self)
        layout.setContentsMargins(1, 1, 1, 1)
        layout.addWidget(self.list)
        self.setStyleSheet(
            f"#searchPopup {{ background: {PALETTE['surface']};"
            f" border: 1px solid {PALETTE['splitter_line']}; }}"
            f"#searchResults {{ background: {PALETTE['surface']}; border: none; outline: none; }}")


class SearchBar(QLineEdit):
    hit_chosen = Signal(object)          # a SearchHit

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("searchBox")
        self.setPlaceholderText("Search  (Ctrl+K)")
        self.setClearButtonEnabled(True)
        self.setFixedWidth(280)
        # Click (or Ctrl+K) only: with Tab focus Qt hands the box the focus at startup,
        # since nearly everything else is NoFocus, and it then swallows the screens' keys.
        self.setFocusPolicy(Qt.ClickFocus)

        self.popup = _ResultsPopup(self)
        self.popup.list.itemClicked.connect(self._choose_item)
        self.popup.installEventFilter(self)      # keys typed while the popup has focus

        self._timer = QTimer(self, singleShot=True, interval=DEBOUNCE_MS)
        self._timer.timeout.connect(self._refresh)
        self.textEdited.connect(lambda _t: self._timer.start())
        self.textChanged.connect(self._on_text_changed)

    # --- results ---
    def _on_text_changed(self, text):
        if not text.strip():                     # cleared (e.g. the clear button)
            self._timer.stop()
            self.popup.hide()

    def _refresh(self):
        hits = search(self.text())
        lst = self.popup.list
        lst.clear()
        if not hits:
            self.popup.hide()
            return
        for hit in hits:
            item = QListWidgetItem()
            item.setData(HIT_ROLE, hit)
            item.setToolTip(f"{hit.title}\n{hit.subtitle}" if hit.subtitle else hit.title)
            lst.addItem(item)
        lst.setCurrentRow(0)
        rows = min(len(hits), MAX_ROWS)
        self.popup.setFixedSize(max(POPUP_WIDTH, self.width()), rows * ROW_HEIGHT + 2)
        right_edge = self.mapToGlobal(QPoint(self.width(), self.height() + 2))
        self.popup.move(right_edge.x() - self.popup.width(), right_edge.y())
        if not self.popup.isVisible():
            self.popup.show()
            self.setFocus()                      # keep typing in the box

    def _choose_item(self, item):
        if item is None:
            return
        hit = item.data(HIT_ROLE)
        self.popup.hide()
        self.clear()
        self.clearFocus()
        self.hit_chosen.emit(hit)

    # --- keys ---
    def event(self, event):
        # Claim our keys before screen shortcuts (Graphs uses Esc, Flashcards the arrows)
        if event.type() == QEvent.ShortcutOverride and event.key() in _OWN_KEYS:
            event.accept()
            return True
        return super().event(event)

    def keyPressEvent(self, event):
        if self._handle_key(event):
            return
        super().keyPressEvent(event)

    def eventFilter(self, obj, event):
        if obj is self.popup and event.type() == QEvent.KeyPress:
            if self._handle_key(event):
                return True
            self.event(event)                    # anything else goes to the text box
            return True
        return super().eventFilter(obj, event)

    def _handle_key(self, event):
        key = event.key()
        lst = self.popup.list
        if key == Qt.Key_Escape:
            if self.popup.isVisible():
                self.popup.hide()
            else:
                self.clear()
                self.clearFocus()
            return True
        if key in (Qt.Key_Down, Qt.Key_Up):
            if not self.popup.isVisible():
                if self.text().strip():
                    self._refresh()
                return True
            step = 1 if key == Qt.Key_Down else -1
            lst.setCurrentRow(max(0, min(lst.count() - 1, lst.currentRow() + step)))
            return True
        if key in (Qt.Key_Return, Qt.Key_Enter):
            if self._timer.isActive():           # Enter right after typing: use fresh results
                self._timer.stop()
                self._refresh()
            if self.popup.isVisible():
                self._choose_item(lst.currentItem())
            return True
        return False

    def focus_search(self):
        """Ctrl+K: jump to the box with its text selected."""
        self.setFocus(Qt.ShortcutFocusReason)
        self.selectAll()
