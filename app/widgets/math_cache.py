"""Render inline math to PNG files that are kept between runs.

No Qt here, so `app/prerender.py` can use it from a separate process.
Delete the cache folder at any time; it is rebuilt as needed.
"""
import hashlib
import os
import re
from io import BytesIO
from pathlib import Path

import matplotlib
import matplotlib.patheffects as pe
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

from app.paths import app_data_dir, resource_root
from app.styles import PALETTE

# Textbook-style math font, for every math image in the app (and the prerender process).
matplotlib.rcParams["mathtext.fontset"] = "cm"

LESSON_TEXT = PALETTE["paper_text"]   # text color on the light Learn page
MATH_STROKE = 0.6         # outline width (pt) that thickens thin math strokes; 0 = off
DPI = 300                 # render sharp...
BASE_DPI = 100            # ...then tell Qt to display it at 100-dpi size
MATH_PATTERN = re.compile(r"\$(.+?)\$", re.S)   # finds $...$ pieces in lesson text
RENDER_VERSION = 1        # bump when the drawing code changes, to ignore old images


BUNDLED_DIR = resource_root() / "math_cache"   # prerendered at build time, shipped read-only


def cache_dir():
    """Where new images are written. CALC_APP_CACHE_DIR overrides it (the build uses that
    to prerender straight into the folder that ships with the app)."""
    override = os.environ.get("CALC_APP_CACHE_DIR")
    d = Path(override) if override else app_data_dir() / "math_cache"
    d.mkdir(parents=True, exist_ok=True)
    return d


def cache_key(tex, fontsize, color, stroke=MATH_STROKE, dpi=DPI):
    parts = [tex, fontsize, color, dpi, stroke, RENDER_VERSION, matplotlib.__version__,
             matplotlib.rcParams["mathtext.fontset"]]
    return hashlib.md5("|".join(map(str, parts)).encode()).hexdigest()


def cache_path(tex, fontsize, color, stroke=MATH_STROKE, dpi=DPI):
    return cache_dir() / (cache_key(tex, fontsize, color, stroke, dpi) + ".png")


def render_png_bytes(tex, fontsize=18, color="black", stroke=MATH_STROKE, dpi=DPI):
    """PNG bytes for one math piece. Raises ValueError on LaTeX mathtext can't parse.
    stroke: outline width (pt) that thickens thin strokes. Lessons use MATH_STROKE;
    flashcards and formula cards pass 0 for the plain, thinner look."""
    fig = Figure()
    FigureCanvasAgg(fig)
    fx = [pe.withStroke(linewidth=stroke, foreground=color)] if stroke else []
    fig.text(0, 0, f"${tex}$", fontsize=fontsize, color=color, path_effects=fx)
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, transparent=True,
                bbox_inches="tight", pad_inches=0.05)
    return buf.getvalue()


def ensure_png(tex, fontsize=18, color="black", stroke=MATH_STROKE, dpi=DPI):
    """Path to the cached PNG, rendering it first if needed."""
    path = cache_path(tex, fontsize, color, stroke, dpi)
    if not path.exists():
        shipped = BUNDLED_DIR / path.name
        if shipped.exists():
            return shipped
        data = render_png_bytes(tex, fontsize, color, stroke, dpi)
        tmp = path.with_name(f"{path.stem}.{os.getpid()}.tmp")
        tmp.write_bytes(data)
        os.replace(tmp, path)      # atomic: readers never see a half-written file
    return path


_parser = None


def bad_tex(tex):
    """The parse error message if mathtext can't draw `tex`, else None."""
    global _parser
    if _parser is None:
        from matplotlib.mathtext import MathTextParser
        _parser = MathTextParser("path")
    try:
        _parser.parse(f"${tex}$")
        return None
    except Exception as e:                       # ValueError for syntax errors
        return str(e).strip().splitlines()[-1] if str(e).strip() else type(e).__name__
