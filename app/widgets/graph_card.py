from PySide6.QtCore import Qt, Signal, QRect
from PySide6.QtGui import QPainter
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout, QWidget


def fit_rect(image_w, image_h, slot_w, slot_h):
    """(x, y, w, h): the largest rectangle with the image's shape that fits in the slot,
    centered. Nothing is cropped; leftover space is split evenly on both sides."""
    scale = min(slot_w / image_w, slot_h / image_h)
    w, h = round(image_w * scale), round(image_h * scale)
    return (slot_w - w) // 2, (slot_h - h) // 2, w, h


class _Thumb(QWidget):
    """Fixed height, stretches in width, shows the whole image scaled to fit."""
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
        # size in logical pixels, so a high-DPI screenshot isn't drawn at double size
        ratio = self.pixmap.devicePixelRatio() or 1
        x, y, w, h = fit_rect(self.pixmap.width() / ratio, self.pixmap.height() / ratio,
                              self.width(), self.height())
        p.drawPixmap(QRect(x, y, w, h), self.pixmap)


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
