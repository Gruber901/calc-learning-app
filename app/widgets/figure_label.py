"""A lesson figure (see app/widgets/figures.py) shown as a centered image."""
from PySide6.QtCore import Qt
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QLabel

from app.widgets.figures import ensure_png
from app.widgets.math_cache import BASE_DPI, DPI


class FigureLabel(QLabel):
    def __init__(self, spec, background=None, parent=None):
        super().__init__(parent)
        self.setAlignment(Qt.AlignCenter)
        try:
            pix = QPixmap(str(ensure_png(spec, bg=background)))
            pix.setDevicePixelRatio(DPI / BASE_DPI)
            self.setPixmap(pix)
        except Exception:                 # a bad label: show nothing rather than crash
            self.hide()
