"""Render inline math to PNG files that are kept between runs.

No Qt here, so `app/prerender.py` can use it from a separate process.
Delete the cache folder at any time; it is rebuilt as needed.
"""
import hashlib
import os
from io import BytesIO
from pathlib import Path

import matplotlib
import matplotlib.patheffects as pe
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure

# The app already gets this from app/widgets/math_render.py; set it here too so a
# separate prerender process draws exactly the same images.
matplotlib.rcParams["mathtext.fontset"] = "cm"

LESSON_TEXT = "#1a1a1a"   # text color on the light Learn page
MATH_STROKE = 0.6         # outline width (pt) that thickens thin math strokes; 0 = off
DPI = 300                 # render sharp...
BASE_DPI = 100            # ...then tell Qt to display it at 100-dpi size
RENDER_VERSION = 1        # bump when the drawing code changes, to ignore old images


def cache_dir():
    base = os.environ.get("LOCALAPPDATA") or os.path.join(Path.home(), ".cache")
    d = Path(base) / "CalcLearningApp" / "math_cache"
    d.mkdir(parents=True, exist_ok=True)
    return d


def cache_key(tex, fontsize, color):
    parts = [tex, fontsize, color, DPI, MATH_STROKE, RENDER_VERSION, matplotlib.__version__,
             matplotlib.rcParams["mathtext.fontset"]]
    return hashlib.md5("|".join(map(str, parts)).encode()).hexdigest()


def cache_path(tex, fontsize, color):
    return cache_dir() / (cache_key(tex, fontsize, color) + ".png")


def render_png_bytes(tex, fontsize=18, color="black"):
    """PNG bytes for one math piece. Raises ValueError on LaTeX mathtext can't parse."""
    fig = Figure()
    FigureCanvasAgg(fig)
    fx = [pe.withStroke(linewidth=MATH_STROKE, foreground=color)] if MATH_STROKE else []
    fig.text(0, 0, f"${tex}$", fontsize=fontsize, color=color, path_effects=fx)
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=DPI, transparent=True,
                bbox_inches="tight", pad_inches=0.05)
    return buf.getvalue()


def ensure_png(tex, fontsize=18, color="black"):
    """Path to the cached PNG, rendering it first if needed."""
    path = cache_path(tex, fontsize, color)
    if not path.exists():
        data = render_png_bytes(tex, fontsize, color)
        tmp = path.with_name(f"{path.stem}.{os.getpid()}.tmp")
        tmp.write_bytes(data)
        os.replace(tmp, path)      # atomic: readers never see a half-written file
    return path
