from PySide6.QtCore import Qt, QRectF
from PySide6.QtGui import QColor, QPainter
from PySide6.QtWidgets import QSplitter, QSplitterHandle

from app.styles import PALETTE

LINE = QColor(PALETTE["splitter_line"])
LINE_HOVER = QColor(PALETTE["accent"])
GRIP = QColor(PALETTE["splitter_grip"])


class GripHandle(QSplitterHandle):
    def __init__(self, orientation, parent):
        super().__init__(orientation, parent)
        self._hover = False

    def enterEvent(self, event):
        self._hover = True
        self.update()                       # repaint with hover color
        super().enterEvent(event)

    def leaveEvent(self, event):
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        w, h = self.width(), self.height()

        p.fillRect(QRectF((w - 2) / 2, 0, 2, h), LINE_HOVER if self._hover else LINE)

        grip_w, grip_h = 6, 36              # the small rectangle
        p.setPen(Qt.NoPen)
        p.setBrush(GRIP)
        p.drawRoundedRect(QRectF((w - grip_w) / 2, (h - grip_h) / 2, grip_w, grip_h), 3, 3)


class GripSplitter(QSplitter):
    def createHandle(self):
        return GripHandle(self.orientation(), self)