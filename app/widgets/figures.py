"""Lesson figures drawn by matplotlib and cached as PNGs.

No Qt here, so `app/prerender.py` can fill the cache from a background process.
A figure spec lives in lesson JSON, on a `figure` block or as the `figure` field of an
example or question. It is one dict, or a list of dicts drawn side by side. Labels are
mathtext without the $ signs; leave one out to draw that part unlabeled. Every kind
takes an optional `caption`: plain text under the picture (may contain $math$).

right-triangle   {"kind": "right-triangle", "base": 12, "height": 5,
                  "angle": "\\theta", "adj": "12", "opp": "5", "hyp": "13"}
    base/height: drawing proportions (horizontal leg, vertical leg); default 4 by 3.
    The right angle is bottom right, `angle` labels the bottom-left vertex and
    `top_angle` the top one. Side labels: `adj` (bottom leg), `opp` (right leg), `hyp`.

unit-circle      {"kind": "unit-circle", "degrees": 150, "angle": "\\frac{5\\pi}{6}",
                  "point": "(\\cos\\theta,\\ \\sin\\theta)", "triangle": true, "ref": "\\frac{\\pi}{6}"}
    `degrees`: where the point sits (omit for an empty circle). `angle` labels the arc
    from the positive x-axis. `triangle`: shade the reference triangle (drop to the
    x-axis); `ref` labels its angle at the origin, `x_leg`/`y_leg` its legs.
    `astc`: true writes which functions are positive in each quadrant.

trig-graph       {"kind": "trig-graph", "functions": ["sin", "cos"], "periods": 1}
    sin x and/or cos x from 0 to 2π·periods, with ticks every π/2.

riemann          {"kind": "riemann", "f": "x^2", "a": 0, "b": 2, "n": 4, "method": "left"}
    The curve y = f(x) over [a, b] with n slices shaded by `method`: left, right,
    midpoint (rectangles), trapezoid, or simpson (parabolas; n must be even). `f` is one
    of RIEMANN_FUNCTIONS. `pi_ticks`: label the x ticks as multiples of π.

area             {"kind": "area", "f": "1/x^2", "a": 1, "b": 6, "to_infinity": "right"}
    The region under y = f(x) from a to b, shaded. `to_infinity` ("right", "left" or
    "both") runs it off the edge with a →∞ mark; b (or a) is then just where the picture
    stops. `asymptote`: x of a dashed vertical asymptote (needed when f blows up at a).
    `ymax`: cut the picture off at this height. `g`: a second function, dashed, for comparisons.

sequence         {"kind": "sequence", "a": "n/(n+1)", "n": 15, "limit": 1}
    Dots (n, aₙ) for n = 1..n. `a` is one of SEQUENCES. `limit`: a dashed horizontal line
    at that height, labeled L = limit, or with `limit_label` (mathtext, e.g. "L = e").

partial-sums     {"kind": "partial-sums", "a": "1/2^n", "n": 8, "limit": 1}
    Bars for the terms aₙ and a line for the partial sums Sₙ, n = 1..n. `a` is one of
    SERIES. `limit` / `limit_label` as for sequence (the label defaults to S = limit).

taylor           {"kind": "taylor", "f": "1/(1-x)", "a": 0, "n": [2, 5, 10],
                  "xmin": -1.5, "xmax": 1.5, "ymin": -2, "ymax": 6, "interval": true}
    y = f(x) and its Taylor polynomials Pₙ about the center a (default 0) for one degree
    or a list of up to 3 (0 to 15). `f` is one of series_math.FUNCTIONS. `interval`: mark
    the interval of convergence (a − R, a + R) on the x-axis.
"""
import hashlib
import json
import math
import os
from fractions import Fraction
from io import BytesIO

import matplotlib
import matplotlib.patheffects as pe
import numpy as np
from matplotlib.backends.backend_agg import FigureCanvasAgg
from matplotlib.figure import Figure
from matplotlib.patches import Arc, Circle, Polygon
from matplotlib.ticker import FuncFormatter, MaxNLocator

from app.styles import PALETTE
from app.widgets import series_math
from app.widgets.math_cache import BUNDLED_DIR, DPI, LESSON_TEXT, cache_dir

FIGURE_VERSION = 21           # bump when the drawing code changes, to ignore old images
FONT_SIZE = 17
PANEL_INCHES = 2.6           # one panel unit at display size (BASE_DPI)
CIRCLE_SCALE = 1.35          # unit circles are drawn this many panel units wide

KIND_KEYS = {
    "right-triangle": {"base", "height", "angle", "top_angle", "adj", "opp", "hyp"},
    "unit-circle": {"degrees", "angle", "point", "triangle", "ref", "x_leg", "y_leg", "astc"},
    "trig-graph": {"functions", "periods"},
    "riemann": {"f", "a", "b", "n", "method", "pi_ticks"},
    "area": {"f", "a", "b", "g", "to_infinity", "asymptote", "ymax", "label_x"},
    "revolution": {"f", "g", "a", "b", "axis", "slice_x", "label_x", "band"},
    "arc": {"f", "a", "b", "segments", "triangle_x", "label_x", "pi_ticks"},
    "sequence": {"a", "n", "limit", "limit_label"},
    "partial-sums": {"a", "n", "limit", "limit_label"},
    "taylor": {"f", "a", "n", "xmin", "xmax", "ymin", "ymax", "interval"},
}
KINDS = set(KIND_KEYS)
MATH_KEYS = ("angle", "top_angle", "adj", "opp", "hyp", "point", "ref", "x_leg", "y_leg", "limit_label")
GRAPH_FUNCTIONS = {"sin": np.sin, "cos": np.cos}
# name -> (function, TeX, smallest x it is defined at)
RIEMANN_FUNCTIONS = {
    "x": (lambda x: x, "x", None),
    "x^2": (lambda x: x ** 2, "x^2", None),
    "x^3": (lambda x: x ** 3, "x^3", None),
    "sqrt(x)": (np.sqrt, "\\sqrt{x}", 0.0),
    "1/x": (lambda x: 1 / x, "\\frac{1}{x}", 1e-9),
    "sin(x)": (np.sin, "\\sin x", None),
    "e^x": (np.exp, "e^x", None),
    "1/x^2": (lambda x: 1 / x ** 2, "\\frac{1}{x^2}", 1e-9),
    "1/sqrt(x)": (lambda x: 1 / np.sqrt(x), "\\frac{1}{\\sqrt{x}}", 1e-9),
    "e^-x": (lambda x: np.exp(-x), "e^{-x}", None),
    "e^-x^2": (lambda x: np.exp(-x ** 2), "e^{-x^2}", None),
    "1/(1+x^2)": (lambda x: 1 / (1 + x ** 2), "\\frac{1}{1 + x^2}", None),
    "(1+e^-x)/x": (lambda x: (1 + np.exp(-x)) / x, "\\frac{1 + e^{-x}}{x}", 1e-9),
    "x/2": (lambda x: x / 2, "\\frac{x}{2}", None),
    "sqrt(4-x^2)": (lambda x: np.sqrt(np.clip(4 - x ** 2, 0, None)), "\\sqrt{4 - x^2}", -2.0),
    "x^1.5": (lambda x: np.clip(x, 0, None) ** 1.5, "x^{3/2}", 0.0),
    "sqrt(1-x^2)": (lambda x: np.sqrt(np.clip(1 - x ** 2, 0, None)), "\\sqrt{1 - x^2}", -1.0),
    "ln(cos(x))": (lambda x: np.log(np.cos(x)), "\\ln(\\cos x)", None),
}


def _fn(name):
    """(function, TeX, smallest x) for a RIEMANN_FUNCTIONS name, or a constant for a number."""
    if _number(name):
        return (lambda x, c=float(name): np.full_like(np.asarray(x, dtype=float), c)), f"{name:g}", None
    return RIEMANN_FUNCTIONS[name]


def _known_fn(name):
    return _number(name) or name in RIEMANN_FUNCTIONS


def _recursive_sqrt2(ns):
    """a₁ = 1, aₙ₊₁ = √(2 + aₙ), for each n in ns."""
    out, a = [], 1.0
    for _ in range(int(max(ns))):
        out.append(a)
        a = math.sqrt(2 + a)
    return np.array([out[int(n) - 1] for n in ns])


# name -> (aₙ as a function of an array of n, TeX for "aₙ = ...")
SEQUENCES = {
    "1/n": (lambda n: 1 / n, "a_n = \\frac{1}{n}"),
    "n/(n+1)": (lambda n: n / (n + 1), "a_n = \\frac{n}{n+1}"),
    "(-1)^n": (lambda n: (-1.0) ** n, "a_n = (-1)^n"),
    "(-1)^n/n": (lambda n: (-1.0) ** n / n, "a_n = \\frac{(-1)^n}{n}"),
    "sin(n)/n": (lambda n: np.sin(n) / n, "a_n = \\frac{\\sin n}{n}"),
    "0.8^n": (lambda n: 0.8 ** n, "a_n = (0.8)^n"),
    "n^(1/n)": (lambda n: n ** (1 / n), "a_n = n^{1/n}"),
    "(1+1/n)^n": (lambda n: (1 + 1 / n) ** n, "a_n = \\left(1 + \\frac{1}{n}\\right)^n"),
    "ln(n)/n": (lambda n: np.log(n) / n, "a_n = \\frac{\\ln n}{n}"),
    "sqrt(2+a)": (_recursive_sqrt2, "a_{n+1} = \\sqrt{2 + a_n},\\ a_1 = 1"),
}
# name -> (aₙ as a function of an array of n, TeX for the series), summed from n = 1
SERIES = {
    "1/2^n": (lambda n: 0.5 ** n, "\\sum_{n=1}^{\\infty} \\frac{1}{2^n}"),
    "1/n": (lambda n: 1 / n, "\\sum_{n=1}^{\\infty} \\frac{1}{n}"),
    "1/(n(n+1))": (lambda n: 1 / (n * (n + 1)), "\\sum_{n=1}^{\\infty} \\frac{1}{n(n+1)}"),
    "(-1)^(n+1)": (lambda n: (-1.0) ** (n + 1), "\\sum_{n=1}^{\\infty} (-1)^{n+1}"),
    "n/(n+1)": (lambda n: n / (n + 1), "\\sum_{n=1}^{\\infty} \\frac{n}{n+1}"),
    "(-1)^(n+1)/n": (lambda n: (-1.0) ** (n + 1) / n, "\\sum_{n=1}^{\\infty} \\frac{(-1)^{n+1}}{n}"),
}
RIEMANN_METHODS = {"left": "L", "right": "R", "midpoint": "M", "trapezoid": "T", "simpson": "S"}


def _panels(spec):
    return spec if isinstance(spec, list) else [spec]


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool)


def problems(spec):
    """A list of what's wrong with a figure spec (empty if it's fine). Used by the validator."""
    out = []
    panels = _panels(spec)
    if not panels:
        return ["figure is an empty list"]
    for p in panels:
        if not isinstance(p, dict):
            out.append(f"figure part {p!r} isn't an object")
            continue
        kind = p.get("kind")
        if kind not in KINDS:
            out.append(f"figure kind {kind!r} must be one of {', '.join(sorted(KINDS))}")
            continue
        extra = set(p) - KIND_KEYS[kind] - {"kind", "caption"}
        if extra:
            out.append(f"{kind} figure has unknown keys: {', '.join(sorted(extra))}")
        if kind == "right-triangle":
            for k in ("base", "height"):
                if not _number(p.get(k, 1)) or p.get(k, 1) <= 0:
                    out.append(f"figure {k} {p.get(k)!r} must be a positive number")
        elif kind == "unit-circle":
            if "degrees" in p and not _number(p["degrees"]):
                out.append(f"figure degrees {p['degrees']!r} must be a number")
            if (p.get("triangle") or p.get("ref")) and "degrees" not in p:
                out.append("unit-circle triangle/ref needs 'degrees'")
        elif kind == "trig-graph":
            fns = p.get("functions")
            if not (isinstance(fns, list) and fns and set(fns) <= set(GRAPH_FUNCTIONS)):
                out.append(f"figure functions {fns!r} must be a list from {sorted(GRAPH_FUNCTIONS)}")
            if not _number(p.get("periods", 1)) or not 0 < p.get("periods", 1) <= 3:
                out.append(f"figure periods {p.get('periods')!r} must be a number from 0 to 3")
        elif kind == "riemann":
            out += _riemann_problems(p)
        elif kind == "area":
            out += _area_problems(p)
        elif kind == "revolution":
            out += _revolution_problems(p)
        elif kind == "arc":
            out += _arc_problems(p)
        elif kind == "sequence":
            out += _sequence_problems(p, SEQUENCES)
        elif kind == "partial-sums":
            out += _sequence_problems(p, SERIES)
        elif kind == "taylor":
            out += _taylor_problems(p)
    return out


def _sequence_problems(p, names):
    out = []
    if p.get("a") not in names:
        out.append(f"figure a {p.get('a')!r} must be one of {', '.join(names)}")
    n = p.get("n")
    if not (isinstance(n, int) and not isinstance(n, bool) and 3 <= n <= 40):
        out.append(f"figure n {n!r} must be a whole number from 3 to 40")
    if "limit" in p and not _number(p["limit"]):
        out.append(f"figure limit {p['limit']!r} must be a number")
    if "limit_label" in p and "limit" not in p:
        out.append("figure limit_label needs a limit")
    return out


def _arc_problems(p):
    out = []
    if p.get("f") not in RIEMANN_FUNCTIONS:
        out.append(f"figure f {p.get('f')!r} must be one of {', '.join(RIEMANN_FUNCTIONS)}")
    a, b = p.get("a"), p.get("b")
    if not (_number(a) and _number(b) and a < b):
        out.append(f"figure needs numbers a < b (got {a!r}, {b!r})")
    elif p.get("f") in RIEMANN_FUNCTIONS:
        low = RIEMANN_FUNCTIONS[p["f"]][2]
        if low is not None and a < low:
            out.append(f"figure f {p['f']} isn't defined at a = {a}")
        if "triangle_x" in p and not (_number(p["triangle_x"]) and a <= p["triangle_x"] < b):
            out.append(f"figure triangle_x {p['triangle_x']!r} must be a number in [a, b)")
    n = p.get("segments", 1)
    if not (isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= 12):
        out.append(f"figure segments {n!r} must be a whole number from 1 to 12")
    if "label_x" in p and not _number(p["label_x"]):
        out.append(f"figure label_x {p['label_x']!r} must be a number")
    return out


def _revolution_problems(p):
    out = []
    for key in ("f", "g"):
        if (key == "f" or key in p) and not _known_fn(p.get(key)):
            out.append(f"figure {key} {p.get(key)!r} must be a number or one of {', '.join(RIEMANN_FUNCTIONS)}")
    a, b = p.get("a"), p.get("b")
    if not (_number(a) and _number(b) and a < b):
        out.append(f"figure needs numbers a < b (got {a!r}, {b!r})")
    elif _known_fn(p.get("f")):
        low = _fn(p["f"])[2]
        if low is not None and a < low:
            out.append(f"figure f {p['f']} isn't defined at a = {a}")
        if "slice_x" in p and not (_number(p["slice_x"]) and a <= p["slice_x"] <= b):
            out.append(f"figure slice_x {p['slice_x']!r} must be a number in [a, b]")
    for key in ("axis", "label_x"):
        if key in p and not _number(p[key]):
            out.append(f"figure {key} {p[key]!r} must be a number")
    return out


def _area_problems(p):
    out = []
    for key in ("f", "g"):
        if (key == "f" or key in p) and p.get(key) not in RIEMANN_FUNCTIONS:
            out.append(f"figure {key} {p.get(key)!r} must be one of {', '.join(RIEMANN_FUNCTIONS)}")
    a, b = p.get("a"), p.get("b")
    if not (_number(a) and _number(b) and a < b):
        out.append(f"figure needs numbers a < b (got {a!r}, {b!r})")
    elif p.get("f") in RIEMANN_FUNCTIONS:
        low = RIEMANN_FUNCTIONS[p["f"]][2]
        if low is not None and a < low and p.get("asymptote") != a:
            out.append(f"figure f {p['f']} isn't defined at a = {a} (mark it with \"asymptote\": {a})")
    if p.get("to_infinity", "right") not in ("right", "left", "both"):
        out.append(f"figure to_infinity {p['to_infinity']!r} must be right, left or both")
    if "ymax" in p and not (_number(p["ymax"]) and p["ymax"] > 0):
        out.append(f"figure ymax {p['ymax']!r} must be a positive number")
    for key in ("asymptote", "label_x"):
        if key in p and not _number(p[key]):
            out.append(f"figure {key} {p[key]!r} must be a number")
    return out


def _riemann_problems(p):
    out = []
    if p.get("f") not in RIEMANN_FUNCTIONS:
        out.append(f"figure f {p.get('f')!r} must be one of {', '.join(RIEMANN_FUNCTIONS)}")
    if p.get("method") not in RIEMANN_METHODS:
        out.append(f"figure method {p.get('method')!r} must be one of {', '.join(RIEMANN_METHODS)}")
    a, b, n = p.get("a"), p.get("b"), p.get("n")
    if not (_number(a) and _number(b) and a < b):
        out.append(f"figure needs numbers a < b (got {a!r}, {b!r})")
    elif p.get("f") in RIEMANN_FUNCTIONS:
        low = RIEMANN_FUNCTIONS[p["f"]][2]
        if low is not None and a < low:
            out.append(f"figure f {p['f']} isn't defined at a = {a}")
    if not (isinstance(n, int) and not isinstance(n, bool) and 1 <= n <= 16):
        out.append(f"figure n {n!r} must be a whole number from 1 to 16")
    elif p.get("method") == "simpson" and n % 2:
        out.append("figure: Simpson's rule needs an even n")
    return out


def labels(spec):
    """Every mathtext label in a spec, for the validator's parse check."""
    return [p[k] for p in _panels(spec) if isinstance(p, dict) for k in MATH_KEYS if p.get(k)]


def _unit(x, y):
    n = math.hypot(x, y)
    return x / n, y / n


def _label_size(ax, label, fontsize=FONT_SIZE):
    """(width, height) of a math label in the axes' data units."""
    t = ax.text(0, 0, f"${label}$", fontsize=fontsize)
    box = t.get_window_extent(ax.figure.canvas.get_renderer())
    t.remove()
    (x0, y0), (x1, y1) = ax.transData.inverted().transform([[box.x0, box.y0], [box.x1, box.y1]])
    return x1 - x0, y1 - y0


def _away(dx, dy):
    """Text alignment for a label pushed in direction (dx, dy) from its anchor."""
    ha = "center" if abs(dx) < 0.3 else ("left" if dx > 0 else "right")
    va = "center" if abs(dy) < 0.3 else ("bottom" if dy > 0 else "top")
    return dict(ha=ha, va=va)


def _caption(ax, p, color, below=-0.04):
    if p.get("caption"):
        ax.annotate(p["caption"], xy=(0.5, below), xycoords="axes fraction", ha="center", va="top",
                    color=color, fontsize=FONT_SIZE - 4)


# --- right triangle ---
def _triangle_shape(p):
    b, h = float(p.get("base", 4)), float(p.get("height", 3))
    return b / max(b, h), h / max(b, h)


def _draw_triangle(ax, p, color, top):
    ax.set_aspect("equal")
    ax.axis("off")
    b, h = _triangle_shape(p)                            # longest leg is 1 unit
    A, B, C = (0.0, 0.0), (b, 0.0), (b, h)               # angle vertex, right angle, top
    ax.add_patch(Polygon([A, B, C], closed=True, facecolor=PALETTE["figure_fill"],
                         edgecolor=color, linewidth=2, joinstyle="round"))
    m = 0.07 * min(1, 2.5 * min(b, h))                   # right-angle square
    ax.plot([b - m, b - m, b], [0, m, m], color=color, linewidth=1.3)

    def side(key, mid, normal):
        if p.get(key):
            nx, ny = normal
            ax.annotate(f"${p[key]}$", xy=mid, xytext=(nx * 9, ny * 9), textcoords="offset points",
                        color=color, fontsize=FONT_SIZE, **_away(nx, ny))

    side("adj", (b / 2, 0), (0, -1))
    side("opp", (b, h / 2), (1, 0))
    side("hyp", (b / 2, h / 2), _unit(-h, b))

    if p.get("caption"):
        ax.annotate(p["caption"], xy=(b / 2, 0), xytext=(0, -38), ha="center", va="top",
                    color=color, fontsize=FONT_SIZE - 4, textcoords="offset points")
    ax.set_xlim(-0.05, b + 0.05)
    ax.set_ylim(-0.05, top + 0.05)                       # shared top: panels share a baseline
    ax.apply_aspect()                                    # final data scale, for measuring labels

    # Angle labels go inside the triangle, as close to their vertex as their measured
    # size allows, so a thin corner pushes its label further in instead of overlapping.
    theta = math.degrees(math.atan2(h, b))
    slope = h / b                                        # rise of the hypotenuse per unit
    r = 0.16 * min(1, 2 * min(b, h) / max(b, h) + 0.4)
    gap = 0.03
    if p.get("angle"):
        w, hl = _label_size(ax, p["angle"])
        x = max(r + gap, (hl + 2 * gap) / slope)         # left edge, where it fits under the hypotenuse
        ra = x - gap                                     # a thin angle gets a wider arc, next to its label
        ax.add_patch(Arc(A, 2 * ra, 2 * ra, theta1=0, theta2=theta, color=color, linewidth=1.3))
        ax.text(x, x * slope / 2, f"${p['angle']}$", ha="left", va="center",
                color=color, fontsize=FONT_SIZE)
    if p.get("top_angle"):
        ax.add_patch(Arc(C, 2 * r, 2 * r, theta1=180 + theta, theta2=270, color=color, linewidth=1.3))
        w, hl = _label_size(ax, p["top_angle"])
        depth = max(r + gap + hl / 2, hl / 2 + (w + 2 * gap) * slope)   # label center below the top
        width = depth / slope                            # triangle width at that depth
        ax.text(b - width / 2, h - depth, f"${p['top_angle']}$", ha="center", va="center",
                color=color, fontsize=FONT_SIZE)


# --- unit circle ---
def _draw_unit_circle(ax, p, color, bg):
    ax.set_aspect("equal")
    ax.axis("off")
    lim = 1.38
    ax.set_xlim(-lim, lim)
    ax.set_ylim(-lim, lim)
    axis = PALETTE["figure_axis"]
    arrow = dict(arrowstyle="-|>", color=axis, linewidth=1.2, shrinkA=0, shrinkB=0)
    ax.annotate("", xy=(1.3, 0), xytext=(-1.3, 0), arrowprops=arrow)
    ax.annotate("", xy=(0, 1.3), xytext=(0, -1.3), arrowprops=arrow)
    ax.text(1.3, -0.06, "$x$", color=axis, fontsize=FONT_SIZE - 2, ha="right", va="top")
    ax.text(0.06, 1.3, "$y$", color=axis, fontsize=FONT_SIZE - 2, ha="left", va="top")
    ax.add_patch(Circle((0, 0), 1, fill=False, edgecolor=color, linewidth=1.8))
    ax.apply_aspect()                                    # final data scale, for measuring labels
    halo = [pe.withStroke(linewidth=5, foreground=bg)]   # page color behind labels that cross a line

    if p.get("astc"):
        # Letter on the outside, words toward the x-axis, so the bottom row clears the circle.
        for (sx, sy), letter, words in (((1, 1), "A", "\\mathrm{all} > 0"), ((-1, 1), "S", "\\sin > 0"),
                                        ((-1, -1), "T", "\\tan > 0"), ((1, -1), "C", "\\cos > 0")):
            ax.text(0.45 * sx, 0.6 * sy, f"$\\mathbf{{{letter}}}$", color=color,
                    fontsize=FONT_SIZE + 5, ha="center", va="center")
            ax.text(0.45 * sx, 0.27 * sy, f"${words}$",
                    color=color, fontsize=FONT_SIZE - 3, ha="center", va="center")

    if "degrees" not in p:
        _caption(ax, p, color)
        return
    deg = float(p["degrees"])
    a = math.radians(deg)
    cx, cy = math.cos(a), math.sin(a)
    if abs(cx) < 1e-9:
        cx = 0.0
    if abs(cy) < 1e-9:
        cy = 0.0
    if p.get("triangle") and cx and cy:
        ax.add_patch(Polygon([(0, 0), (cx, 0), (cx, cy)], closed=True, facecolor=PALETTE["figure_fill"],
                             edgecolor=color, linewidth=1.4))
        m = 0.07
        sx, sy = -math.copysign(m, cx), math.copysign(m, cy)
        ax.plot([cx + sx, cx + sx, cx], [0, sy, sy], color=color, linewidth=1.1)
        if p.get("x_leg"):
            ax.annotate(f"${p['x_leg']}$", xy=(cx / 2, 0), xytext=(0, -6 if cy > 0 else 6),
                        textcoords="offset points", color=color, fontsize=FONT_SIZE - 2,
                        ha="center", va="top" if cy > 0 else "bottom", path_effects=halo)
        if p.get("y_leg"):
            ax.annotate(f"${p['y_leg']}$", xy=(cx, cy / 2), xytext=(6 if cx > 0 else -6, 0),
                        textcoords="offset points", color=color, fontsize=FONT_SIZE - 2,
                        ha="left" if cx > 0 else "right", va="center", path_effects=halo)
        if p.get("ref"):
            base = 0.0 if cx > 0 else 180.0
            if cx > 0 and cy < 0:
                base = 360.0
            end = deg % 360
            lo, hi = sorted((base, end))
            # Like the triangle's angle label: as near the origin as fits under the ray.
            slope = abs(cy / cx)
            w, hl = _label_size(ax, p["ref"], FONT_SIZE - 3)
            gap = 0.03
            d = max(0.3, (hl + 2 * gap) / slope)
            ax.add_patch(Arc((0, 0), 2 * (d - gap), 2 * (d - gap), theta1=lo, theta2=hi,
                             color=color, linewidth=1.2))
            ax.text(math.copysign(d, cx), math.copysign(d * slope / 2, cy), f"${p['ref']}$",
                    color=color, fontsize=FONT_SIZE - 3, va="center", path_effects=halo,
                    ha="left" if cx > 0 else "right")
    ax.plot([0, cx], [0, cy], color=PALETTE["figure_ray"], linewidth=2.2, solid_capstyle="round")
    ax.plot([cx], [cy], "o", color=PALETTE["figure_ray"], markersize=7)
    if p.get("angle"):
        lo, hi = sorted((0.0, deg))
        ax.add_patch(Arc((0, 0), 0.3, 0.3, theta1=lo, theta2=hi, color=PALETTE["figure_ray"],
                         linewidth=1.4))
        mid = math.radians((lo + hi) / 2)
        d = (math.cos(mid), math.sin(mid))
        ax.annotate(f"${p['angle']}$", xy=(0.15 * d[0], 0.15 * d[1]), xytext=(d[0] * 22, d[1] * 22),
                    textcoords="offset points", color=PALETTE["figure_ray"], fontsize=FONT_SIZE - 1,
                    path_effects=halo,
                    ha="center", va="center")
    if p.get("point"):
        ax.annotate(f"${p['point']}$", xy=(cx, cy), xytext=(cx * 10, cy * 10), textcoords="offset points",
                    color=color, fontsize=FONT_SIZE - 2, path_effects=halo, **_away(cx, cy))
    _caption(ax, p, color)


# --- graphs of sine and cosine ---
def _pi_label(k):
    """TeX for k·π/2."""
    f = Fraction(k, 2)
    if f == 0:
        return "$0$"
    num = "\\pi" if f.numerator == 1 else f"{f.numerator}\\pi"
    return f"${num}$" if f.denominator == 1 else f"$\\frac{{{num}}}{{{f.denominator}}}$"


def _draw_trig_graph(ax, p, color):
    periods = p.get("periods", 1)
    end = 2 * math.pi * periods
    x = np.linspace(0, end, 600)
    axis = PALETTE["figure_axis"]
    for name in p["functions"]:
        c = PALETTE[f"figure_{name}"]
        y = GRAPH_FUNCTIONS[name](x)
        ax.plot(x, y, color=c, linewidth=2.4)
        ax.annotate(f"$\\{name}\\,x$", xy=(end, y[-1]), xytext=(6, 0), textcoords="offset points",
                    color=c, fontsize=FONT_SIZE - 1, ha="left", va="center")
    ax.axhline(0, color=axis, linewidth=1.2)
    ax.axvline(0, color=axis, linewidth=1.2)
    ticks = list(range(0, int(round(4 * periods)) + 1))
    ax.set_xticks([k * math.pi / 2 for k in ticks], [_pi_label(k) for k in ticks])
    ax.set_yticks([-1, 0, 1], ["$-1$", "$0$", "$1$"])
    ax.grid(True, color=axis, alpha=0.35, linestyle=":", linewidth=1)
    ax.tick_params(colors=color, labelsize=FONT_SIZE - 3, length=0, pad=6)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_xlim(-0.1, end + 0.1)
    ax.set_ylim(-1.2, 1.2)
    _caption(ax, p, color, below=-0.2)


def _tick_label(v, pi_ticks):
    if pi_ticks:
        f = Fraction(v / math.pi).limit_denominator(12)
        if f == 0:
            return "$0$"
        num = "\\pi" if f.numerator == 1 else f"{f.numerator}\\pi"
        return f"${num}$" if f.denominator == 1 else f"$\\frac{{{num}}}{{{f.denominator}}}$"
    return f"${v:g}$"


def _function_axes(ax, color, axis_x, xlim, ylim):
    """x-axis along y = 0 and a y-axis at axis_x with a few labeled ticks, for graphs of
    one function (riemann and area figures). Set the x ticks before calling."""
    axis = PALETTE["figure_axis"]
    ax.axhline(0, color=axis, linewidth=1.2)
    ax.tick_params(colors=color, labelsize=FONT_SIZE - 4, length=3, pad=4)
    for side in ("top", "right", "bottom"):
        ax.spines[side].set_visible(False)
    ax.spines["left"].set_position(("data", axis_x))
    ax.spines["left"].set_color(axis)
    ax.spines["left"].set_linewidth(1.2)
    ax.yaxis.set_major_locator(MaxNLocator(nbins=4, steps=[1, 2, 2.5, 5, 10]))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "" if v == 0 else f"${v:g}$"))  # 0 is on the x-axis
    ax.tick_params(axis="y", colors=color, labelsize=FONT_SIZE - 4, length=3, pad=3)
    ax.annotate("$y$", xy=(axis_x, ylim[1]), xytext=(0, 3), textcoords="offset points",
                color=axis, fontsize=FONT_SIZE - 3, ha="center", va="bottom")   # above the axis's top
    ax.set_xlim(*xlim)
    ax.set_ylim(*ylim)


def _draw_area(ax, p, color):
    f, tex, low = RIEMANN_FUNCTIONS[p["f"]]
    a, b = float(p["a"]), float(p["b"])
    span = b - a
    inf = p.get("to_infinity", "")
    ray = PALETTE["figure_ray"]
    # The shaded region runs from a to b; an infinite side runs to the picture's edge.
    left = a - 0.06 * span if inf in ("left", "both") else a
    right = b
    start = a if low is None or a >= low else low + 0.002 * span     # a is an asymptote
    xs = np.linspace(start, b, 500)
    curve = np.linspace(max(left, start) if low is not None else left,
                        right if inf in ("right", "both") else b + 0.06 * span, 500)
    ytop = p.get("ymax") or float(np.max(f(curve))) * 1.15
    ax.fill_between(xs, 0, f(xs), color=PALETTE["figure_fill"], linewidth=0)
    ax.plot(curve, f(curve), color=color, linewidth=2.2)
    if p.get("g"):
        g, gtex, glow = RIEMANN_FUNCTIONS[p["g"]]
        gx = curve if glow is None else curve[curve > glow]
        ax.plot(gx, g(gx), color=PALETTE["figure_cos"], linewidth=2, linestyle="--")
        xg = a + 0.12 * span
        ax.annotate(f"$y = {gtex}$", xy=(xg, g(xg)), xytext=(8, 8), textcoords="offset points",
                    color=PALETTE["figure_cos"], fontsize=FONT_SIZE - 3, ha="left", va="bottom")
    if p.get("asymptote") is not None:
        ax.axvline(p["asymptote"], color=PALETTE["figure_axis"], linewidth=1.2, linestyle="--")
    xl = p.get("label_x", a + 0.45 * span)
    ax.annotate(f"$y = {tex}$", xy=(xl, f(xl)), xytext=(6, 6), textcoords="offset points",
                color=color, fontsize=FONT_SIZE - 2, ha="left", va="bottom")
    # The ∞ marks sit just past the ends of the x-axis, clear of the curve.
    if inf in ("right", "both"):
        ax.annotate("$\\to\\infty$", xy=(right, 0), xytext=(4, 0), textcoords="offset points",
                    color=ray, fontsize=FONT_SIZE - 1, ha="left", va="center")
    if inf in ("left", "both"):
        ax.annotate("$-\\infty\\leftarrow$", xy=(left, 0), xytext=(-4, 0), textcoords="offset points",
                    color=ray, fontsize=FONT_SIZE - 1, ha="right", va="center")
    if left <= 0 <= right:
        axis_x = 0.0
    else:                                                # y-axis just left of the region
        axis_x = left = left - 0.06 * span
    ticks = [float(v) for v in MaxNLocator(nbins=6, steps=[1, 2, 5, 10]).tick_values(left, right)
             if left <= v <= right]
    if inf not in ("left", "both"):                      # always label where the region starts
        ticks = sorted([a] + [t for t in ticks if abs(t - a) > 0.08 * span])
    ax.set_xticks(ticks, [f"${t:g}$" for t in ticks])
    _function_axes(ax, color, axis_x, (left, curve[-1]), (0, ytop))
    _caption(ax, p, color, below=-0.18)


def _draw_revolution(ax, p, color):
    """The region between f and g (or the axis) on [a, b], its mirror image across the
    axis y = c (the solid's outline), and one slice drawn as a disk or washer."""
    from matplotlib.patches import Ellipse
    f, tex, _ = _fn(p["f"])
    g, gtex = (_fn(p["g"])[:2]) if "g" in p else (None, None)
    a, b, c = float(p["a"]), float(p["b"]), float(p.get("axis", 0))
    span = b - a
    xs = np.linspace(a, b, 400)
    top = f(xs)
    inner = g(xs) if g else np.full_like(xs, c)
    mirror = lambda y: 2 * c - y
    ray, fill, axis_color = PALETTE["figure_ray"], PALETTE["figure_fill"], PALETTE["figure_axis"]

    # The solid: the band swept by the region, above and below the axis.
    ax.fill_between(xs, top, inner, color=fill, linewidth=0)
    ax.fill_between(xs, mirror(top), mirror(inner), color=fill, linewidth=0, alpha=0.6)
    ax.plot(xs, top, color=color, linewidth=2.2)
    ax.plot(xs, mirror(top), color=color, linewidth=1.2, linestyle=":")
    if g:
        ax.plot(xs, inner, color=color, linewidth=2.2)
        ax.plot(xs, mirror(inner), color=color, linewidth=1.2, linestyle=":")
    for x in (a, b):                                    # the solid's flat ends
        ax.plot([x, x], [mirror(f(x)), f(x)], color=color, linewidth=1, linestyle=":")
    # Axis of rotation.
    ax.axhline(c, color=ray, linewidth=1.3, linestyle=(0, (6, 4)))
    if c != 0:
        ax.annotate(f"$y = {c:g}$", xy=(b + 0.06 * span, c), xytext=(0, 4), textcoords="offset points",
                    color=ray, fontsize=FONT_SIZE - 3, ha="right", va="bottom")

    # One slice: a disk (or washer) of thickness dx at slice_x, seen slightly from the side.
    x0 = float(p.get("slice_x", a + 0.6 * span))
    R = abs(float(f(np.array([x0]))[0]) - c)
    r = abs(float(g(np.array([x0]))[0]) - c) if g else 0.0
    w = 0.07 * span
    band = p.get("band")                                 # surface area: a thin ring, not a solid disk
    ax.add_patch(Ellipse((x0, c), w, 2 * R, facecolor="none" if band else PALETTE["figure_fill"],
                         edgecolor=ray, linewidth=3.2 if band else 1.6, zorder=4))
    if r > 0:
        ax.add_patch(Ellipse((x0, c), w * r / R if R else w, 2 * r, facecolor="white", edgecolor=ray,
                             linewidth=1.3, zorder=5))
    arrow = dict(arrowstyle="-|>", color=ray, linewidth=1.3, shrinkA=0, shrinkB=0)
    sign = 1 if float(f(np.array([x0]))[0]) >= c else -1
    ax.annotate("", xy=(x0 + w * 0.9, c + sign * R), xytext=(x0 + w * 0.9, c), arrowprops=arrow, zorder=6)
    ax.annotate("$f(x)$" if band else "$R$", xy=(x0 + w * 0.9, c + sign * R * 0.6), xytext=(4, 0),
                textcoords="offset points", color=ray, fontsize=FONT_SIZE - 2, ha="left", va="center", zorder=6)
    if band:                                             # the band's slant width along the curve
        ax.annotate("$ds$", xy=(x0, c + sign * R), xytext=(-6, 6 * sign), textcoords="offset points",
                    color=ray, fontsize=FONT_SIZE - 2, ha="right", va="bottom" if sign > 0 else "top", zorder=6)
    if r > 0:
        ax.annotate("", xy=(x0 - w * 0.9, c + sign * r), xytext=(x0 - w * 0.9, c), arrowprops=arrow, zorder=6)
        ax.annotate("$r$", xy=(x0 - w * 0.9, c + sign * r * 0.5), xytext=(-4, 0), textcoords="offset points",
                    color=ray, fontsize=FONT_SIZE - 2, ha="right", va="center", zorder=6)

    # Curve labels, next to the upper curves.
    xl = float(p.get("label_x", a + 0.25 * span))
    ax.annotate(f"$y = {tex}$", xy=(xl, float(f(np.array([xl]))[0])), xytext=(-4, 6), textcoords="offset points",
                color=color, fontsize=FONT_SIZE - 3, ha="right", va="bottom")
    if g and p["g"] != 0:                                # y = 0 is the x-axis: no label needed
        xg = a + 0.85 * span
        ax.annotate(f"$y = {gtex}$", xy=(xg, float(g(np.array([xg]))[0])), xytext=(4, -6),
                    textcoords="offset points", color=color, fontsize=FONT_SIZE - 3, ha="left", va="top")

    ys = np.concatenate([top, mirror(top), inner, [c]])
    pad = 0.08 * (ys.max() - ys.min())
    ticks = [float(v) for v in MaxNLocator(nbins=5, steps=[1, 2, 5, 10]).tick_values(a, b) if a <= v <= b]
    ax.set_xticks(ticks, [f"${t:g}$" for t in ticks])
    left = a - 0.08 * span if a > 0 else a - 0.04 * span
    axis_x = 0.0 if left <= 0 <= b else left
    _function_axes(ax, color, axis_x, (left, b + 0.06 * span), (ys.min() - pad, ys.max() + pad))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "" if v == 0 else f"${v:g}$"))
    _caption(ax, p, color, below=-0.14)


def _draw_arc(ax, p, color):
    """The curve with its arc from a to b highlighted. Optional: a polygon of `segments`
    chords along the arc, and a magnified dx/dy/ds triangle on the tangent at triangle_x."""
    f, tex, low = RIEMANN_FUNCTIONS[p["f"]]
    a, b = float(p["a"]), float(p["b"])
    span = b - a
    ray, axis_color = PALETTE["figure_ray"], PALETTE["figure_axis"]
    pad = 0.08 * span
    start = a - pad if low is None else max(a - pad, low)
    xc = np.linspace(start, b + pad, 400)
    xa = np.linspace(a, b, 400)
    ax.plot(xc, f(xc), color=color, linewidth=1.3)
    ax.plot(xa, f(xa), color=ray, linewidth=3.2, solid_capstyle="round")
    ax.plot([a, b], [f(np.array([a]))[0], f(np.array([b]))[0]], "o", color=ray, markersize=6, zorder=5)
    n = p.get("segments", 1)
    if n > 1:
        px = np.linspace(a, b, n + 1)
        ax.plot(px, f(px), color=color, linewidth=1.6, linestyle="--", marker="o", markersize=4, zorder=4)
    yall = np.concatenate([f(xc), [0.0]])
    ylo, yhi = float(yall.min()), float(yall.max())
    ypad = 0.12 * (yhi - ylo or 1)

    if "triangle_x" in p:
        x0 = float(p["triangle_x"])
        y0 = float(f(np.array([x0]))[0])
        eps = 1e-5 * span
        slope = float((f(np.array([x0 + eps])) - f(np.array([x0 - eps])))[0] / (2 * eps))
        h = 0.2 * span
        x1, y1 = x0 + h, y0 + slope * h
        ax.add_patch(Polygon([(x0, y0), (x1, y0), (x1, y1)], closed=True, facecolor=PALETTE["figure_fill"],
                             edgecolor=color, linewidth=1.3, zorder=3))
        txt = dict(textcoords="offset points", color=color, fontsize=FONT_SIZE - 2)
        below = slope >= 0
        ax.annotate("$dx$", xy=((x0 + x1) / 2, y0), xytext=(0, -6 if below else 6),
                    ha="center", va="top" if below else "bottom", **txt)
        ax.annotate("$dy$", xy=(x1, (y0 + y1) / 2), xytext=(5, 0), ha="left", va="center", **txt)
        ax.annotate("$ds$", xy=((x0 + x1) / 2, (y0 + y1) / 2), xytext=(-6, 6 if below else -6),
                    ha="right", va="bottom" if below else "top", **{**txt, "color": ray})
        ylo, yhi = min(ylo, y0, y1), max(yhi, y0, y1)

    # Label up-left of a rising curve, down-left of a falling one: either way, off the curve.
    xl = float(p.get("label_x", a + 0.3 * span))
    yl = float(f(np.array([xl]))[0])
    rising = float(f(np.array([xl + 1e-4 * span]))[0]) >= yl
    ax.annotate(f"$y = {tex}$", xy=(xl, yl), xytext=(-6, 8 if rising else -8), textcoords="offset points",
                color=color, fontsize=FONT_SIZE - 2, ha="right", va="bottom" if rising else "top")
    ticks = [a, b] if p.get("pi_ticks") else \
        [float(v) for v in MaxNLocator(nbins=5, steps=[1, 2, 5, 10]).tick_values(a, b) if a <= v <= b]
    if a not in ticks:
        ticks = sorted([a] + [t for t in ticks if abs(t - a) > 0.08 * span])
    ax.set_xticks(ticks, [_tick_label(t, p.get("pi_ticks")) for t in ticks])
    left = start - 0.04 * span
    axis_x = 0.0 if left <= 0 <= b + pad else left
    _function_axes(ax, color, axis_x, (left, b + pad), (ylo - ypad, yhi + ypad))
    if ylo < 0:                                           # 0 is a real level here; label it
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"${(0.0 if abs(v) < 1e-12 else v):g}$"))
    _caption(ax, p, color, below=-0.16)


def _draw_riemann(ax, p, color):
    f, tex, low = RIEMANN_FUNCTIONS[p["f"]]
    a, b, n, method = float(p["a"]), float(p["b"]), p["n"], p["method"]
    xs = np.linspace(a, b, n + 1)
    dx = (b - a) / n
    pad = 0.04 * (b - a)                                 # the curve runs just past a and b
    start = a - pad if low is None else max(a - pad, low + 0.02 * (b - a))
    if a == 0:
        start = 0.0                                      # don't cross the y-axis (it sits at x = 0)
    xc = np.linspace(start, b + pad, 400)
    yc = f(xc)
    fill, ray = PALETTE["figure_fill"], PALETTE["figure_ray"]
    edge = dict(facecolor=fill, edgecolor=color, linewidth=1.1)
    dots = []
    if method in ("left", "right", "midpoint"):
        shift = {"left": 0.0, "right": 1.0, "midpoint": 0.5}[method]
        for x0 in xs[:-1]:
            s = x0 + shift * dx
            h = f(s)
            ax.add_patch(Polygon([(x0, 0), (x0, h), (x0 + dx, h), (x0 + dx, 0)], closed=True, **edge))
            dots.append((s, h))
    elif method == "trapezoid":
        for x0, x1 in zip(xs[:-1], xs[1:]):
            ax.add_patch(Polygon([(x0, 0), (x0, f(x0)), (x1, f(x1)), (x1, 0)], closed=True, **edge))
        dots = [(x, f(x)) for x in xs]
    else:                                                # simpson: a parabola through each 3 points
        for i in range(0, n, 2):
            px = xs[i:i + 3]
            coef = np.polyfit(px, f(px), 2)
            xx = np.linspace(px[0], px[2], 60)
            yy = np.polyval(coef, xx)
            ax.add_patch(Polygon([(px[0], 0), *zip(xx, yy), (px[2], 0)], closed=True, **edge))
            ax.plot(xx, yy, color=ray, linewidth=1.4, linestyle="--")
        dots = [(x, f(x)) for x in xs]
    ax.plot(xc, yc, color=color, linewidth=2.2)
    ax.plot([d[0] for d in dots], [d[1] for d in dots], "o", color=ray, markersize=5, zorder=5)

    ticks = xs if n <= 8 else xs[[0, -1]]
    ax.set_xticks(ticks, [_tick_label(t, p.get("pi_ticks")) for t in ticks])
    ytop = max(float(np.max(yc)), 0) * 1.12 or 1
    ybot = min(float(np.min(yc)), 0) * 1.12
    # y-axis at x = 0 when [a, b] reaches it, otherwise just left of a (so 1/x on [1, 2]
    # doesn't spend half the picture on empty space).
    if a <= 0 <= b:
        axis_x, left = 0.0, min(xc[0] - pad * 0.3, -pad * 0.3)
    else:
        axis_x = left = a - 0.12 * (b - a)
    _function_axes(ax, color, axis_x, (left, b + pad), (ybot, ytop))
    ax.annotate(f"$y = {tex}$", xy=(xc[-1], yc[-1]), xytext=(4, 0), textcoords="offset points",
                color=color, fontsize=FONT_SIZE - 2, ha="left", va="center")
    ax.text(0.5, 1.03, f"${RIEMANN_METHODS[method]}_{{{n}}}$", transform=ax.transAxes,
            color=ray, fontsize=FONT_SIZE + 1, ha="center", va="bottom")   # above the plot, clear of the curve
    _caption(ax, p, color, below=-0.18)


def _n_axes(ax, p, color, count, values, default_label, caption_below=-0.18):
    """Shared by sequence and partial-sums figures: whole-number x ticks, the dashed limit
    line (if any), and axes that take in every value plus the limit and 0."""
    other = PALETTE["figure_cos"]
    limit = p.get("limit")
    if limit is not None:
        ax.axhline(limit, color=other, linewidth=1.6, linestyle="--", zorder=1)
        label = p.get("limit_label") or f"{default_label} = {limit:g}"
        ax.annotate(f"${label}$", xy=(count + 0.6, limit), xytext=(4, 3 if limit == 0 else 0),
                    textcoords="offset points", color=other, fontsize=FONT_SIZE - 3, ha="left",
                    va="bottom" if limit == 0 else "center")
    known = list(values) + ([limit] if limit is not None else []) + [0]
    lo, hi = min(known), max(known)
    pad = 0.12 * ((hi - lo) or 1)
    ticks = [float(v) for v in MaxNLocator(nbins=6, integer=True, steps=[1, 2, 5, 10]).tick_values(1, count)
             if 1 <= v <= count]
    ax.set_xticks(ticks, [f"${t:g}$" for t in ticks])
    _function_axes(ax, color, 0.0, (0, count + 0.6), (lo - pad if lo < 0 else 0, hi + pad))
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "" if v == 0 else f"${v:g}$"))
    ax.annotate("$n$", xy=(count + 0.6, 0), xytext=(4, -3), textcoords="offset points",   # below an L = 0 label
                color=PALETTE["figure_axis"], fontsize=FONT_SIZE - 3, ha="left", va="top")
    _caption(ax, p, color, below=caption_below)


def _draw_sequence(ax, p, color):
    fn, tex = SEQUENCES[p["a"]]
    count = p["n"]
    ns = np.arange(1, count + 1, dtype=float)
    vals = fn(ns)
    ax.plot(ns, vals, "o", color=PALETTE["figure_ray"], markersize=6, zorder=5)
    _n_axes(ax, p, color, count, vals, "L")
    ax.text(0.5, 1.06, f"${tex}$", transform=ax.transAxes, color=color,
            fontsize=FONT_SIZE - 2, ha="center", va="bottom")


def _draw_partial_sums(ax, p, color):
    fn, tex = SERIES[p["a"]]
    count = p["n"]
    ns = np.arange(1, count + 1, dtype=float)
    terms = fn(ns)
    sums = np.cumsum(terms)
    ax.bar(ns, terms, width=0.6, color=PALETTE["figure_fill"], edgecolor=PALETTE["figure_ray"],
           linewidth=1, zorder=2, label="$a_n$")
    ax.plot(ns, sums, "-o", color=PALETTE["figure_sin"], linewidth=2, markersize=5, zorder=5,
            label="$S_n$")
    _n_axes(ax, p, color, count, list(terms) + list(sums), "S", caption_below=-0.3)
    # a one-row legend under the n ticks, where it can't cover any data
    legend = ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=2, frameon=False,
                       fontsize=FONT_SIZE - 3, handlelength=1.4, columnspacing=1.6, borderaxespad=0)
    for text in legend.get_texts():
        text.set_color(color)
    ax.text(0.5, 1.06, f"${tex}$", transform=ax.transAxes, color=color,
            fontsize=FONT_SIZE - 2, ha="center", va="bottom")


def _taylor_problems(p):
    out = []
    name = p.get("f")
    if name not in series_math.FUNCTIONS:
        return [f"figure f {name!r} must be one of {', '.join(series_math.FUNCTIONS)}"]
    a = p.get("a", 0)
    if not _number(a) or not series_math.center_ok(name, a):
        out.append(f"figure a {a!r} isn't a center where {name} is defined")
    degrees = p.get("n") if isinstance(p.get("n"), list) else [p.get("n")]
    if not (1 <= len(degrees) <= 3 and all(isinstance(d, int) and not isinstance(d, bool)
                                            and 0 <= d <= 15 for d in degrees)):
        out.append(f"figure n {p.get('n')!r} must be a whole number from 0 to 15, or a list of up to 3")
    for lo, hi in (("xmin", "xmax"), ("ymin", "ymax")):
        if not (_number(p.get(lo)) and _number(p.get(hi)) and p[lo] < p[hi]):
            out.append(f"figure needs numbers {lo} < {hi}")
    if _number(a) and _number(p.get("xmin")) and _number(p.get("xmax")) and not p["xmin"] < a < p["xmax"]:
        out.append("figure center a must be between xmin and xmax")
    return out


def _draw_taylor(ax, p, color):
    name = p["f"]
    f, tex = series_math.FUNCTIONS[name][:2]
    a = float(p.get("a", 0))
    degrees = p["n"] if isinstance(p["n"], list) else [p["n"]]
    x0, x1, y0, y1 = (float(p[k]) for k in ("xmin", "xmax", "ymin", "ymax"))
    xs = np.linspace(x0, x1, 600)
    with np.errstate(all="ignore"):
        ys = f(xs)
    ys = np.where(np.isfinite(ys) & (ys > y0 - (y1 - y0)) & (ys < y1 + (y1 - y0)), ys, np.nan)  # break at asymptotes
    radius = series_math.radius(name, a)
    if p.get("interval") and math.isfinite(radius):
        lo, hi = a - radius, a + radius
        ax.axvspan(max(lo, x0), min(hi, x1), color=PALETTE["figure_fill"], linewidth=0, zorder=0)
        for edge in (lo, hi):
            if x0 < edge < x1:
                ax.axvline(edge, color=PALETTE["figure_axis"], linewidth=1, linestyle="--", zorder=1)
    ax.plot(xs, ys, color=color, linewidth=2.6, label=f"$y = {tex}$", zorder=3)
    styles = [PALETTE["figure_sin"], PALETTE["figure_cos"], PALETTE["correct"]]
    for d, c in zip(degrees, styles):
        ax.plot(xs, series_math.taylor_poly(name, a, d, xs), color=c, linewidth=1.8, linestyle="--",
                label=f"$P_{{{d}}}$", zorder=4)
    ax.plot([a], [float(f(np.array(a)))], "o", color=color, markersize=5, zorder=5)
    ticks = [float(v) for v in MaxNLocator(nbins=6, steps=[1, 2, 2.5, 5, 10]).tick_values(x0, x1) if x0 <= v <= x1]
    ax.set_xticks(ticks, ["" if t == 0 else f"${t:g}$" for t in ticks])
    _function_axes(ax, color, 0.0 if x0 <= 0 <= x1 else x0, (x0, x1), (y0, y1))
    # no label at the very bottom, where it would sit on the x tick labels
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: "" if v == 0 or v <= y0 else f"${v:g}$"))
    legend = ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.1), ncol=len(degrees) + 1, frameon=False,
                       fontsize=FONT_SIZE - 3, handlelength=1.4, columnspacing=1.4, borderaxespad=0)
    for text in legend.get_texts():
        text.set_color(color)
    _caption(ax, p, color, below=-0.3)


def _shape(p):
    """(width, height) in panel units."""
    kind = p.get("kind")
    if kind in ("riemann", "area", "arc", "sequence", "partial-sums", "taylor"):
        return 1.7, 1.0
    if kind == "revolution":
        return 1.7, 1.25
    if kind == "unit-circle":
        return CIRCLE_SCALE, CIRCLE_SCALE
    if kind == "trig-graph":
        return 1.1 + 0.75 * p.get("periods", 1), 0.8
    return _triangle_shape(p)


def render_png_bytes(spec, color=LESSON_TEXT, dpi=DPI, bg=None):
    bg = bg or PALETTE["paper_box"]
    panels = _panels(spec)
    shapes = [_shape(p) for p in panels]
    widths = [w for w, _ in shapes]
    height = max(h for _, h in shapes)
    tri_top = max([h for p, (_, h) in zip(panels, shapes) if p.get("kind") == "right-triangle"] or [1])
    fig = Figure(figsize=(PANEL_INCHES * (sum(widths) + 0.5 * (len(panels) - 1)),
                          PANEL_INCHES * height))
    FigureCanvasAgg(fig)
    grid = fig.add_gridspec(1, len(panels), width_ratios=widths, wspace=0.5)
    for i, p in enumerate(panels):
        ax = fig.add_subplot(grid[0, i])
        kind = p.get("kind")
        if kind == "unit-circle":
            _draw_unit_circle(ax, p, color, bg)
        elif kind == "trig-graph":
            _draw_trig_graph(ax, p, color)
        elif kind == "riemann":
            _draw_riemann(ax, p, color)
        elif kind == "area":
            _draw_area(ax, p, color)
        elif kind == "revolution":
            _draw_revolution(ax, p, color)
        elif kind == "arc":
            _draw_arc(ax, p, color)
        elif kind == "sequence":
            _draw_sequence(ax, p, color)
        elif kind == "partial-sums":
            _draw_partial_sums(ax, p, color)
        elif kind == "taylor":
            _draw_taylor(ax, p, color)
        else:
            _draw_triangle(ax, p, color, tri_top)
    buf = BytesIO()
    fig.savefig(buf, format="png", dpi=dpi, transparent=True, bbox_inches="tight", pad_inches=0.08)
    return buf.getvalue()


def cache_key(spec, color=LESSON_TEXT, dpi=DPI, bg=None):
    colors = sorted((k, v) for k, v in PALETTE.items() if k.startswith("figure_"))
    parts = [json.dumps(spec, sort_keys=True), color, dpi, bg or PALETTE["paper_box"], FIGURE_VERSION, matplotlib.__version__,
             matplotlib.rcParams["mathtext.fontset"], colors]
    return "fig-" + hashlib.md5("|".join(map(str, parts)).encode()).hexdigest()


def cached(spec, color=LESSON_TEXT, dpi=DPI, bg=None):
    name = cache_key(spec, color, dpi, bg) + ".png"
    return (cache_dir() / name).exists() or (BUNDLED_DIR / name).exists()


def ensure_png(spec, color=LESSON_TEXT, dpi=DPI, bg=None):
    """Path to the cached PNG for a figure spec, rendering it first if needed.
    bg: the color behind the figure (default the lesson card's), used for label halos."""
    path = cache_dir() / (cache_key(spec, color, dpi, bg) + ".png")
    if not path.exists():
        shipped = BUNDLED_DIR / path.name
        if shipped.exists():
            return shipped
        tmp = path.with_name(f"{path.stem}.{os.getpid()}.tmp")
        tmp.write_bytes(render_png_bytes(spec, color, dpi, bg))
        os.replace(tmp, path)
    return path
