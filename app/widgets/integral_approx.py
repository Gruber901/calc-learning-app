"""widgets/integral_approx.py
Visualize Left / Right / Midpoint / Trapezoid / Simpson approximations of a definite integral.

Layout (top to bottom): dropdowns, graph, a / b / n sliders, hand-written math panel.
The math (approximate, error_bound, slice_shapes) is plain functions with no Qt in them,
so it can be tested on its own.
"""
import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.collections import PolyCollection
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QLabel, QSlider,
                               QVBoxLayout, QWidget)
from app.widgets.functions import FUNCTIONS
from app.widgets.layout import scrolling_panel

X_MAX = 2 * np.pi      # every function is drawn on 0 .. 2*pi
STEP = 0.5             # a and b snap to multiples of this
N_MAX = 100
POS, NEG = "#4C9BE8", "#E8744C"   # positive / negative area colors
BAND = "#F0F0F0"                  # odd-row shade (even rows stay white)
TOP_PAD, BOTTOM_PAD = 0.07, 0.03 
# ---------------------------------------------------------------- data
# f = function, F = antiderivative (for the exact value),
# d1 / d2 / d4 = 1st, 2nd, 4th derivatives (for the error bound), tex = how it prints.


METHODS = {
    "Left endpoint": "left",
    "Right endpoint": "right",
    "Midpoint": "midpoint",
    "Trapezoid": "trapezoid",
    "Simpson's rule": "simpson",
}
LETTER = dict(left="L", right="R", midpoint="M", trapezoid="T", simpson="S")

SYMBOLIC = {
    "left": r"L_n = \Delta x\,[\,f(x_0) + f(x_1) + f(x_2) + \cdots + f(x_{n-1})\,]",
    "right": r"R_n = \Delta x\,[\,f(x_1) + f(x_2) + f(x_3) + \cdots + f(x_n)\,]",
    "midpoint": r"M_n = \Delta x\,[\,f(m_1) + f(m_2) + f(m_3) + \cdots + f(m_n)\,],\ m_i = \frac{x_{i-1}+x_i}{2}",
    "trapezoid": r"T_n = \frac{\Delta x}{2}\,[\,f(x_0) + 2f(x_1) + 2f(x_2) + \cdots + 2f(x_{n-1}) + f(x_n)\,]",
    "simpson": r"S_n = \frac{\Delta x}{3}\,[\,f(x_0) + 4f(x_1) + 2f(x_2) + 4f(x_3) + \cdots + 4f(x_{n-1}) + f(x_n)\,]",
}
# (formula, which derivative K uses)
ERROR_FORMULA = {
    "left": (r"|E| \leq \frac{K_1\,(b-a)^2}{2n},\quad K_1 = \max|f'(x)|", 1),
    "right": (r"|E| \leq \frac{K_1\,(b-a)^2}{2n},\quad K_1 = \max|f'(x)|", 1),
    "midpoint": (r"|E| \leq \frac{K_2\,(b-a)^3}{24\,n^2},\quad K_2 = \max|f''(x)|", 2),
    "trapezoid": (r"|E| \leq \frac{K_2\,(b-a)^3}{12\,n^2},\quad K_2 = \max|f''(x)|", 2),
    "simpson": (r"|E| \leq \frac{K_4\,(b-a)^5}{180\,n^4},\quad K_4 = \max|f^{(4)}(x)|", 4),
}


# ---------------------------------------------------------------- math (no Qt)
def approximate(key, f, a, b, n):
    """Every rule is: approx = pref * sum(coefs * f(pts)). Only pts/coefs/pref differ."""
    if key == "simpson" and n % 2:
        raise ValueError("Simpson's rule needs an even n")
    dx = (b - a) / n
    xs = np.linspace(a, b, n + 1)
    if key == "left":
        pts, coefs, pref = xs[:-1], np.ones(n), dx
    elif key == "right":
        pts, coefs, pref = xs[1:], np.ones(n), dx
    elif key == "midpoint":
        pts, coefs, pref = (xs[:-1] + xs[1:]) / 2, np.ones(n), dx
    elif key == "trapezoid":
        coefs = np.full(n + 1, 2.0); coefs[[0, -1]] = 1
        pts, pref = xs, dx / 2
    else:  # simpson: 1 4 2 4 ... 4 1
        coefs = np.ones(n + 1); coefs[1:-1:2] = 4; coefs[2:-1:2] = 2
        pts, pref = xs, dx / 3
    vals = f(pts)
    return dict(xs=xs, pts=pts, coefs=coefs, vals=vals, pref=pref,
                total=pref * np.sum(coefs * vals))


def error_bound(key, fn, a, b, n):
    """K = max |derivative| on [a, b] (found by sampling), then plug into the formula."""
    order = ERROR_FORMULA[key][1]
    xs = np.linspace(a, b, 2001)
    K = float(np.max(np.abs(fn["d%d" % order](xs))))
    L = b - a
    bound = {"left": K * L**2 / (2*n), "right": K * L**2 / (2*n),
             "midpoint": K * L**3 / (24*n**2), "trapezoid": K * L**3 / (12*n**2),
             "simpson": K * L**5 / (180*n**4)}[key]
    return order, K, bound


def slice_shapes(key, xs, vals, n):
    """Polygons to fill under the curve + a sign for coloring (positive / negative area)."""
    polys, signs = [], []
    if key in ("left", "right", "midpoint"):          # one rectangle per slice
        for x0, x1, y in zip(xs[:-1], xs[1:], vals):
            polys.append([(x0, 0), (x0, y), (x1, y), (x1, 0)]); signs.append(y)
    elif key == "trapezoid":                           # straight top between samples
        for i in range(n):
            y0, y1 = vals[i], vals[i + 1]
            polys.append([(xs[i], 0), (xs[i], y0), (xs[i+1], y1), (xs[i+1], 0)])
            signs.append(y0 + y1)
    else:                                              # simpson: parabola per PAIR of slices
        for i in range(0, n, 2):
            c = np.polyfit(xs[i:i+3], vals[i:i+3], 2)
            xf = np.linspace(xs[i], xs[i+2], 30)
            polys.append([(xs[i], 0)] + list(zip(xf, np.polyval(c, xf))) + [(xs[i+2], 0)])
            signs.append(vals[i] + 4 * vals[i+1] + vals[i+2])
    return polys, signs


def numeric_line(key, n, pref, coefs, vals, total):
    """Plugged-in version: first 3 terms, a cdots, then the last term."""
    def term(c, v):
        s = "%.3f" % v
        return s if c == 1 else "%d(%s)" % (c, s)
    items = [term(c, v) for c, v in zip(coefs, vals)]
    shown = items if len(items) <= 4 else items[:3] + [r"\cdots"] + items[-1:]
    body = " + ".join(shown).replace("+ -", "- ")
    return "%s_{%d} = %.4f\\,[\\," % (LETTER[key], n, pref) + body + "\\,] = %.4f" % total


# ---------------------------------------------------------------- widget
class IntegralApproxPlot(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        # --- widgets ---
        self.fn_box = QComboBox(); self.fn_box.addItems(FUNCTIONS)
        self.method_box = QComboBox(); self.method_box.addItems(METHODS)

        self.fig = Figure(figsize=(8, 4.5), tight_layout=True)
        self.canvas = FigureCanvasQTAgg(self.fig)
        self.ax = self.fig.add_subplot(111)

        self.a_slider = self._slider(0, int(round(X_MAX / STEP)), 0)
        self.b_slider = self._slider(0, int(round(X_MAX / STEP)), 6)
        self.n_slider = self._slider(1, N_MAX, 10)
        self.a_lbl, self.b_lbl, self.n_lbl = QLabel(), QLabel(), QLabel()

        

        self.text_fig = Figure(figsize=(8, 2.8))
        self.text_canvas = FigureCanvasQTAgg(self.text_fig)
        self.text_canvas.setMinimumHeight(320)

        self.readout = QLabel()
        self.readout.setAlignment(Qt.AlignCenter)

        # --- layout ---
        # left column: everything that isn't the graph
        panel = QWidget()
        side = QVBoxLayout(panel)
        side.setContentsMargins(0, 0, 0, 0)
        side.addWidget(QLabel("Function"))
        side.addWidget(self.fn_box)
        side.addWidget(QLabel("Method"))
        side.addWidget(self.method_box)
        side.addLayout(self._control("Start (a)", self.a_slider, self.a_lbl))
        side.addLayout(self._control("Stop (b)", self.b_slider, self.b_lbl))
        side.addLayout(self._control("Slices (n)", self.n_slider, self.n_lbl))
        
        side.addStretch()                       # pushes the controls to the top

        # top row: controls on the left, graph takes all remaining space
        top = QHBoxLayout()
        top.addWidget(scrolling_panel(panel, 260))
        top.addWidget(self.canvas, stretch=1)

        # whole widget: top row, then the math panel and readout across the bottom
        layout = QVBoxLayout(self)
        layout.addLayout(top, stretch=3)
        layout.addWidget(self.text_canvas, stretch=2)
        layout.addWidget(self.readout)

        # --- signals --- (unchanged)
        self.fn_box.currentIndexChanged.connect(self._update)
        self.method_box.currentIndexChanged.connect(self._on_method)
        self.a_slider.valueChanged.connect(self._on_a)
        self.b_slider.valueChanged.connect(self._on_b)
        self.n_slider.valueChanged.connect(self._on_n)
        self._update()

    # --- small helpers
    @staticmethod
    def _slider(lo, hi, val):
        s = QSlider(Qt.Horizontal); s.setRange(lo, hi); s.setValue(val)
        return s

    @staticmethod
    def _control(text, slider, value_label):
        """Name on the left, value on the right, slider underneath (fits a 260px column)."""
        head = QHBoxLayout()
        head.addWidget(QLabel(text)); head.addStretch(); head.addWidget(value_label)
        col = QVBoxLayout()
        col.addLayout(head); col.addWidget(slider)
        return col

    @staticmethod
    def _set(slider, value):
        slider.blockSignals(True); slider.setValue(value); slider.blockSignals(False)

    # --- slider rules
    def _on_a(self):
        if self.a_slider.value() >= self.b_slider.value():     # dragged a into b: stop one step short
            self._set(self.a_slider, self.b_slider.value() - 1)
        self._update()

    def _on_b(self):
        if self.b_slider.value() <= self.a_slider.value():
            self._set(self.b_slider, self.a_slider.value() + 1)
        self._update()

    def _on_method(self):
        self._snap_n()
        self._update()

    def _on_n(self):
        self._snap_n()
        self._update()

    def _snap_n(self):
        """Simpson mode: n must be even, so snap to even values and step by 2."""
        if METHODS[self.method_box.currentText()] == "simpson":
            n = max(self.n_slider.value(), 2)
            n += n % 2
            self._set(self.n_slider, n)
            self.n_slider.setSingleStep(2)
        else:
            self.n_slider.setSingleStep(1)

    # --- redraw everything
    def _update(self):
        fn = FUNCTIONS[self.fn_box.currentText()]
        key = METHODS[self.method_box.currentText()]
        a = self.a_slider.value() * STEP
        b = self.b_slider.value() * STEP
        n = self.n_slider.value()
        self.a_lbl.setText("%.1f" % a); self.b_lbl.setText("%.1f" % b); self.n_lbl.setText(str(n))

        ap = approximate(key, fn["f"], a, b, n)
        exact = float(fn["F"](b) - fn["F"](a))
        self._draw_graph(fn, key, a, b, n, ap)
        self._draw_math(fn, key, a, b, n, ap, exact)
        method = self.method_box.currentText()
        f_text = self.fn_box.currentText().split("= ", 1)[1]      # "y = x²" -> "x²"
        
        self.readout.setText("%s: %.4f  |  Exact: %.4f  |  Error: %.4f"% (method, ap["total"], exact, abs(exact - ap["total"])))

    def _draw_graph(self, fn, key, a, b, n, ap):
        ax = self.ax; ax.clear()
        xf = np.linspace(0, X_MAX, 400); yf = fn["f"](xf)
        lo, hi = min(0, yf.min()), max(0, yf.max())        # fixed per function -> view never jumps
        pad = 0.08 * (hi - lo)

        polys, signs = slice_shapes(key, ap["xs"], ap["vals"], n)
        colors = [POS if s >= 0 else NEG for s in signs]
        ax.add_collection(PolyCollection(polys, facecolors=colors, edgecolors="#1f3b5c",
                                         linewidths=0.6, alpha=0.55))
        ax.plot(xf, yf, color="black", lw=2)
        ax.axhline(0, color="gray", lw=0.8)
        ax.axvline(a, ls="--", color="gray"); ax.axvline(b, ls="--", color="gray")
        ax.set_xlim(-0.2, X_MAX + 0.2); ax.set_ylim(lo - pad, hi + pad)
        ax.set_title("%s, n = %d" % (self.method_box.currentText(), n))
        self.canvas.draw_idle()

    def _draw_math(self, fn, key, a, b, n, ap, exact):
        order, K, bound = error_bound(key, fn, a, b, n)
        lines = [
            r"\int_{%.1f}^{%.1f} %s\,dx = %.4f\ \mathrm{(exact)}" % (a, b, fn["f_latex"], exact),
            SYMBOLIC[key],
            numeric_line(key, n, ap["pref"], ap["coefs"], ap["vals"], ap["total"]),
            ERROR_FORMULA[key][0],
            r"K_%d = %.4f\quad\Rightarrow\quad \mathrm{bound} = %.6f" % (order, K, bound),
            r"\mathrm{actual\ error} = |\mathrm{exact} - \mathrm{approx}| = %.6f" % abs(exact - ap["total"]),
        ]
        self.text_fig.clf()
        row_h = (1 - TOP_PAD - BOTTOM_PAD) / len(lines)
        for i, s in enumerate(lines):
            top = 1 - TOP_PAD - i * row_h
            if i % 2 == 0:                                   # rows 1, 3, 5 get the grey band
                self.text_fig.add_artist(Rectangle(
                    (0.01, top - row_h), 0.98, row_h,        # (x, y of bottom-left), width, height
                    transform=self.text_fig.transFigure,     # figure fractions, not data units
                    facecolor=BAND, edgecolor="none", zorder=0))
            self.text_fig.text(0.03, top - row_h / 2, "$" + s + "$",
                            fontsize=13, va="center", zorder=2)
        self.text_canvas.draw_idle()