from PySide6.QtCore import Qt, Signal, QRect
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget


class _Thumb(QWidget):
    """Fixed height, stretches in width, crops the image to fill."""
    def __init__(self, pixmap=None):
        super().__init__()
        self.pixmap = pixmap
        self.setFixedHeight(220)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        if self.pixmap is None or self.pixmap.isNull():
            p.setPen(Qt.gray)
            p.drawText(self.rect(), Qt.AlignCenter, "Coming soon")
            return

        pw, ph = self.pixmap.width(), self.pixmap.height()      # source size (device px)
        want = self.width() / self.height()                     # shape of the card slot
        if pw / ph > want:                                      # image too wide: trim sides
            sw, sh = int(ph * want), ph
        else:                                                   # image too tall: trim top/bottom
            sw, sh = pw, int(pw / want)

        src = QRect((pw - sw) // 2, (ph - sh) // 2, sw, sh)     # centered crop
        p.drawPixmap(self.rect(), self.pixmap, src)             # Qt maps src -> full widget


class GraphCard(QFrame):
    clicked = Signal(str)

    def __init__(self, entry, pixmap=None):
        super().__init__()
        self.entry = entry
        self.active = entry.factory is not None
        self.setObjectName("GraphCard")
        self.setProperty("soon", not self.active)
        if self.active:
            self.setCursor(Qt.PointingHandCursor)

        layout = QVBoxLayout(self)
        layout.addWidget(_Thumb(pixmap))
        title = QLabel(entry.title if self.active else f"{entry.title} (coming soon)")
        title.setAlignment(Qt.AlignCenter)
        layout.addWidget(title)

    def mouseReleaseEvent(self, e):
        # emit only if released inside the card (so drag-off cancels the click)
        if self.active and e.button() == Qt.LeftButton and self.rect().contains(e.position().toPoint()):
            self.clicked.emit(self.entry.id)