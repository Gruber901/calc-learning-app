import html
import re
from functools import lru_cache

from PySide6.QtCore import Qt
from PySide6.QtGui import QImageReader, QPainter, QPixmap
from PySide6.QtWidgets import QLabel

# Rendering and the on-disk cache live in math_cache (no Qt there, so
# app/prerender.py can fill the cache from a background process).
from app.widgets.math_cache import LESSON_TEXT, MATH_STROKE, DPI, BASE_DPI, ensure_png  # noqa: F401

_MATH = re.compile(r"\$(.+?)\$", re.S)                  # finds $...$ pieces


@lru_cache(maxsize=1024)          # each (tex, size, color) is loaded once per run
def tex_to_pixmap(tex, fontsize=18, color="black"):
    pix = QPixmap(str(ensure_png(tex, fontsize, color)))
    pix.setDevicePixelRatio(DPI / BASE_DPI)
    return pix


@lru_cache(maxsize=256)
def tex_lines_to_pixmap(lines, fontsize=18, color="black"):
    """Several formulas stacked and centered in one pixmap (a card with list latex)."""
    pics = [QPixmap(str(ensure_png(t, fontsize, color))) for t in lines]   # raw device pixels
    gap = round(fontsize * DPI / 72 * 0.3)
    width = max(p.width() for p in pics)
    height = sum(p.height() for p in pics) + gap * (len(pics) - 1)
    out = QPixmap(width, height)
    out.fill(Qt.transparent)
    painter = QPainter(out)
    y = 0
    for p in pics:
        painter.drawPixmap((width - p.width()) // 2, y, p)
        y += p.height() + gap
    painter.end()
    out.setDevicePixelRatio(DPI / BASE_DPI)
    return out


class MathLabel(QLabel):
    """One formula: LaTeX image if possible, plain text fallback.
    A list of strings is drawn as stacked, centered lines."""
    def __init__(self, formula="", formula_tex=None, color=LESSON_TEXT, fontsize=24, parent=None):
        super().__init__(parent)
        self.setWordWrap(True)
        self._color = color                    # optional manual override
        self._fontsize = fontsize
        self.set_formula(formula, formula_tex)

    def set_formula(self, formula, formula_tex=None):
        if formula_tex:
            color = self._color or self.palette().windowText().color().name()
            try:
                if isinstance(formula_tex, str):
                    self.setPixmap(tex_to_pixmap(formula_tex, self._fontsize, color))
                else:
                    self.setPixmap(tex_lines_to_pixmap(tuple(formula_tex), self._fontsize, color))
                self.setAlignment(Qt.AlignCenter if not isinstance(formula_tex, str) else self.alignment())
                return
            except ValueError:
                pass
        self.setText(formula)


@lru_cache(maxsize=1024)          # repeat visits skip the disk lookup
def _math_img(tex, fontsize, color):
    """<img> tag for one math piece, rendering it into the disk cache first if needed."""
    path = ensure_png(tex, fontsize, color)
    size = QImageReader(str(path)).size()      # reads only the PNG header
    r = DPI / BASE_DPI
    w, h = round(size.width() / r), round(size.height() / r)
    return f'<img src="{path}" width="{w}" height="{h}" style="vertical-align:middle">'


def rich_html(text, fontsize=11, color="black"):
    """Turn 'text with $math$ inside' into HTML with inline math images."""
    out, pos = [], 0
    for m in _MATH.finditer(text):
        out.append(html.escape(text[pos:m.start()]))
        try:
            out.append(_math_img(m.group(1), fontsize, color))
        except ValueError:
            out.append(html.escape(m.group(0)))        # bad LaTeX stays visible as text
        pos = m.end()
    out.append(html.escape(text[pos:]))
    return "".join(out).replace("\n", "<br>")


class RichLabel(QLabel):
    """Word-wrapping label where $...$ pieces render as inline math."""
    def __init__(self, text="", fontsize=18, color=LESSON_TEXT, parent=None):
        super().__init__(parent)
        self.setWordWrap(True)
        self.setTextFormat(Qt.RichText)
        self._fontsize = fontsize
        self._color = color                    # optional manual override
        self.set_rich(text)

    def set_rich(self, text):
        color = self._color or self.palette().windowText().color().name()
        self.setText(rich_html(text, self._fontsize, color))