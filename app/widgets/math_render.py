from functools import lru_cache
from io import BytesIO

import matplotlib
from matplotlib.font_manager import FontProperties
from matplotlib.mathtext import math_to_image
from PySide6.QtCore import Qt
from PySide6.QtGui import QImage, QPainter

matplotlib.rcParams["mathtext.fontset"] = "cm"   # textbook look
DPI = 220                                        # render big, draw smaller = sharp
LINE_GAP = int(DPI * 0.08)                       # pixels between stacked lines


def render_latex(latex, size_pt=30, color="#1d2939"):
    """latex: one string, or a list of strings drawn as stacked, centered lines."""
    lines = (latex,) if isinstance(latex, str) else tuple(latex)   # lists aren't hashable
    return _render_stack(lines, size_pt, color)


@lru_cache(maxsize=256)                          # each formula is rendered only once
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
        buf = BytesIO()
        math_to_image(f"${latex}$", buf, prop=FontProperties(size=size_pt),
                      dpi=DPI, format="png", color=color)
        img = QImage.fromData(buf.getvalue(), "PNG")
        return None if img.isNull() else img
    except Exception:
        return None