"""QImage math for flashcards and formula cards (FlipCard, FormulaView).

Drawing and disk caching are done by app/widgets/math_cache.py, the same code the
lessons use. Cards keep their plain, thinner look by passing stroke=0.
"""
from functools import lru_cache

from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter

from app.styles import PALETTE
from app.widgets.math_cache import ensure_png

DPI = 220                                        # render big, draw smaller = sharp
LINE_GAP = int(DPI * 0.08)                       # pixels between stacked lines
CARD_STROKE = 0                                  # no outline: thinner than lesson math


def render_latex(latex, size_pt=30, color=PALETTE["card_ink"]):
    """latex: one string, or a list of strings drawn as stacked, centered lines.
    Returns a QImage, or None if any line isn't valid mathtext."""
    lines = (latex,) if isinstance(latex, str) else tuple(latex)   # lists aren't hashable
    return _render_stack(lines, size_pt, color)


@lru_cache(maxsize=256)                          # each formula is loaded only once per run
def _render_stack(lines, size_pt, color):
    imgs = [_render_line(l, size_pt, color) for l in lines]
    if not imgs or any(i is None for i in imgs):
        return None                              # bad LaTeX: caller falls back to plain text
    if len(imgs) == 1:
        return imgs[0]

    w = max(i.width() for i in imgs)
    h = sum(i.height() for i in imgs) + LINE_GAP * (len(imgs) - 1)
    out = QImage(w, h, QImage.Format.Format_ARGB32)
    out.fill(Qt.GlobalColor.transparent)
    p = QPainter(out)
    y = 0
    for i in imgs:
        p.drawImage((w - i.width()) // 2, y, i)  # center each line horizontally
        y += i.height() + LINE_GAP
    p.end()
    return out


def _render_line(latex, size_pt, color):
    try:
        img = QImage(str(ensure_png(latex, size_pt, color, stroke=CARD_STROKE, dpi=DPI)))
    except Exception:
        return None
    return None if img.isNull() else img
