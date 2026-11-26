from PySide6.QtCore import Qt, QPointF, QRectF, QSize
from PySide6.QtGui import QColor, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QSizePolicy, QWidget

from app.styles import PALETTE
from app.widgets.math_render import render_latex, DPI


class FormulaView(QWidget):
    """White rounded card showing one LaTeX formula, scaled to fit (same look as FlipCard)."""

    def __init__(self, size_pt=40, parent=None):
        super().__init__(parent)
        self._latex, self._size_pt, self._pix = "", size_pt, None
        self.setFixedHeight(110)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)

    def set_latex(self, latex):
        self._latex = latex
        self._rebuild()
        self.update()

    def resizeEvent(self, e):                 # re-fit when the window width changes
        self._rebuild()
        super().resizeEvent(e)

    def _rebuild(self):
        img = render_latex(self._latex, self._size_pt) if self._latex else None
        if not img:
            self._pix = None
            return
        max_w, max_h = max(1, self.width() - 48), max(1, self.height() - 32)
        scale = min(96 / DPI, max_w / img.width(), max_h / img.height())
        dpr = self.devicePixelRatioF()
        size = QSize(max(1, int(img.width() * scale * dpr)),
                     max(1, int(img.height() * scale * dpr)))
        self._pix = QPixmap.fromImage(img.scaled(size, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        self._pix.setDevicePixelRatio(dpr)

    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)
        rect = QRectF(self.rect()).adjusted(2, 2, -2, -2)
        p.setPen(QPen(QColor(PALETTE["card_border"]), 2))
        p.setBrush(QColor(PALETTE["card"]))
        p.drawRoundedRect(rect, 18, 18)
        if self._pix:
            sz = self._pix.deviceIndependentSize()
            p.drawPixmap(QPointF(rect.center().x() - sz.width() / 2,
                                 rect.center().y() - sz.height() / 2), self._pix)