"""Integral test: rectangles of height aₙ = f(n) and width 1, drawn against y = f(x).

Left plot: each rectangle starts at x = n, so together they cover the area under the
curve, and the partial sum is at least the integral. Right plot: the same rectangles
shifted one step left fit under the curve, so the sum minus its first term is at most
the integral. The partial sum is trapped between two integrals, which is why the series
and the integral converge or diverge together. The math (integral, bounds, series_sum)
is plain numpy with no Qt, so it can be tested on its own.
"""
import math

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
from matplotlib.ticker import MaxNLocator
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QComboBox, QHBoxLayout, QLabel, QSlider,
                               QVBoxLayout, QWidget)

from app.styles import PALETTE
from app.widgets.formula_view import FormulaView
from app.widgets.partial_sums import zeta
from app.widgets.layout import scrolling_panel

# --- DATA START ---
# f and its antiderivative F (p is the slider value, used by "p" only); start = first n;
# tex = f(x) for the formula. total: the sum of the whole series, or None if it diverges.
FUNCTIONS = {
    "p": {"label": "1/x^p  (p-series)", "start": 1, "tex": r"\frac{1}{x^{%s}}"},
    "arctan": {"label": "1/(1 + x²)", "start": 1, "tex": r"\frac{1}{1 + x^2}"},
    "xlnx": {"label": "1/(x ln x)", "start": 2, "tex": r"\frac{1}{x\ln x}"},
    "gauss": {"label": "x·e^(−x²)", "start": 1, "tex": r"x e^{-x^2}"},
}
P_RANGE = (0.5, 3.0, 0.1, 2.0)       # slider low, high, step, start
# --- DATA END ---

N_MAX = 40
CANVAS_MAX_W = 820


# ---------------------------------------------------------------- math (no Qt)
def f(key, x, p=None):
    x = np.asarray(x, dtype=float)
    if key == "p":
        return x ** -p
    if key == "arctan":
        return 1 / (1 + x ** 2)
    if key == "xlnx":
        return 1 / (x * np.log(x))
    if key == "gauss":
        return x * np.exp(-x ** 2)
    raise KeyError(key)


def antiderivative(key, x, p=None):
    if key == "p":
        return math.log(x) if abs(p - 1) < 1e-12 else x ** (1 - p) / (1 - p)
    if key == "arctan":
        return math.atan(x)
    if key == "xlnx":
        return math.log(math.log(x))
    if key == "gauss":
        return -0.5 * math.exp(-x * x)
    raise KeyError(key)


def integral(key, a, b, p=None):
    """∫ₐᵇ f(x) dx, exactly."""
    return antiderivative(key, b, p) - antiderivative(key, a, p)


def improper_integral(key, a, p=None):
    """∫ₐ^∞ f(x) dx, or None if it diverges."""
    if key == "p":
        return a ** (1 - p) / (p - 1) if p > 1 + 1e-12 else None
    if key == "arctan":
        return math.pi / 2 - math.atan(a)
    if key == "gauss":
        return 0.5 * math.exp(-a * a)
    return None                                              # 1/(x ln x)


def bounds(key, last, p=None):
    """(lower, S, upper) for the partial sum S = Σ f(n) from n = start to `last`:
    ∫ₛₜₐᵣₜ^(last+1) f ≤ S ≤ f(start) + ∫ₛₜₐᵣₜ^last f."""
    start = FUNCTIONS[key]["start"]
    s = float(np.sum(f(key, np.arange(start, last + 1), p)))
    lower = integral(key, start, last + 1, p)
    upper = float(f(key, start, p)) + integral(key, start, last, p)
    return lower, s, upper


def series_sum(key, p=None):
    """The sum of the whole series, or None if it diverges."""
    if key == "p":
        return zeta(p) if p > 1 + 1e-12 else None
    if key == "arctan":                                      # Σ 1/(1 + n²) = (π coth π − 1)/2
        return (math.pi / math.tanh(math.pi) - 1) / 2
    if key == "gauss":
        return float(np.sum(f(key, np.arange(1, 40))))       # terms after 40 are below 1e-600
    return None


# ---------------------------------------------------------------- widget
class IntegralTest(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._keys = list(FUNCTIONS)

        self.f_box = QComboBox()
        self.f_box.addItems([FUNCTIONS[k]["label"] for k in self._keys])
        self.p_slider = QSlider(Qt.Horizontal)
        lo, hi, step, start = P_RANGE
        self.p_slider.setRange(0, round((hi - lo) / step))
        self.p_slider.setValue(round((start - lo) / step))
        self.n_slider = QSlider(Qt.Horizontal)
        self.n_slider.setRange(3, N_MAX)
        self.n_slider.setValue(8)
        self.p_label, self.n_label = QLabel(), QLabel()
        self.note = QLabel(
            "Each rectangle has width 1 and height aₙ = f(n), so its area is the term aₙ.\n\n"
            "Left: starting each rectangle at x = n, they cover the area under the curve: "
            "the sum is at least the integral.\n\n"
            "Right: shifted one step left, they fit under the curve: the sum without its "
            "first term is at most the integral.\n\n"
            "Trapped between the two, the sum is finite exactly when the integral is.")
        self.note.setWordWrap(True)

        self.fig = Figure(tight_layout=True)
        self.ax_over = self.fig.add_subplot(121)
        self.ax_under = self.fig.add_subplot(122, sharey=self.ax_over)
        self.canvas = FigureCanvasQTAgg(self.fig)
        self.canvas.setMaximumWidth(CANVAS_MAX_W)

        self.formula = FormulaView()
        self.readout = QLabel()
        self.readout.setAlignment(Qt.AlignCenter)
        self.readout.setWordWrap(True)

        panel = QWidget()
        side = QVBoxLayout(panel)
        side.setContentsMargins(0, 0, 0, 0)
        side.addWidget(self.f_box)
        self.p_box = QWidget()
        pb = QVBoxLayout(self.p_box)
        pb.setContentsMargins(0, 0, 0, 0)
        pb.addLayout(self._control("Power (p)", self.p_slider, self.p_label))
        side.addWidget(self.p_box)
        side.addLayout(self._control("Last term (N)", self.n_slider, self.n_label))
        side.addSpacing(12)
        side.addWidget(self.note)
        side.addStretch()

        top = QHBoxLayout()
        top.addWidget(scrolling_panel(panel, 270))
        top.addStretch()
        top.addWidget(self.canvas, stretch=1)
        top.addStretch()

        layout = QVBoxLayout(self)
        layout.addLayout(top, stretch=1)
        layout.addWidget(self.formula)
        layout.addWidget(self.readout)

        self.f_box.currentIndexChanged.connect(self._function_changed)
        self.p_slider.valueChanged.connect(self.redraw)
        self.n_slider.valueChanged.connect(self.redraw)
        self._function_changed(0)

    @staticmethod
    def _control(text, slider, value_label):
        box = QVBoxLayout()
        header = QHBoxLayout()
        header.addWidget(QLabel(text))
        header.addStretch()
        header.addWidget(value_label)
        box.addLayout(header)
        box.addWidget(slider)
        return box

    def _function_changed(self, index):
        self._key = self._keys[index]
        self.p_box.setVisible(self._key == "p")
        self.redraw()

    def p(self):
        lo, _, step, _ = P_RANGE
        return round(lo + self.p_slider.value() * step, 10)

    def _draw(self, ax, key, p, start, last, shift, title):
        ax.clear()
        fill, edge = PALETTE["figure_fill"], PALETTE["figure_ray"]
        for n in range(start, last + 1):
            h = float(f(key, n, p))
            # shifted left, the first rectangle lands before the integral starts: grey, left out
            first_out = shift and n == start
            ax.add_patch(Rectangle((n - shift, 0), 1, h, facecolor="#e4e4e4" if first_out else fill,
                                   edgecolor="#9aa5b1" if first_out else edge, lw=0.9,
                                   ls="--" if first_out else "-", zorder=1))
        x0 = start - 1 if shift else start
        xs = np.linspace(start, last + 1, 400)               # the integral runs from start to N + 1
        ax.plot(xs, f(key, xs, p), color="#2c3e50", lw=2.2, zorder=3)
        ax.fill_between(xs, 0, f(key, xs, p), color=PALETTE["figure_sin"], alpha=0.12, zorder=2,
                        label="area under f: the integral")
        ax.axhline(0, color="gray", lw=0.8)
        ax.set_xlim(x0 - 0.3, last + 1.3)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_title(title, fontsize=11)
        ax.set_xlabel("x")
        ax.grid(alpha=0.25)

    def redraw(self, *_):
        key, p = self._key, (self.p() if self._key == "p" else None)
        start = FUNCTIONS[key]["start"]
        last = self.n_slider.value()
        if p is not None:
            self.p_label.setText(f"{p:g}")
        self.n_label.setText(str(last))

        self._draw(self.ax_over, key, p, start, last, 0, "Sum ≥ integral")
        self._draw(self.ax_under, key, p, start, last, 1, "Sum − first term ≤ integral")
        handles = [Rectangle((0, 0), 1, 1, facecolor=PALETTE["figure_fill"], edgecolor=PALETTE["figure_ray"])]
        area = self.ax_over.collections[0]
        self.ax_over.legend(handles + [area], ["rectangles: the terms", "shaded: the integral"],
                            loc="upper right", frameon=False, fontsize=9)
        top = float(f(key, start, p)) * 1.12
        if key == "gauss":
            top = float(np.max(f(key, np.linspace(start, last + 1, 400)))) * 1.12
        self.ax_over.set_ylim(0, top)
        self.canvas.draw_idle()

        lower, s, upper = bounds(key, last, p)
        if key == "p":
            tex = r"\frac{1}{x}" if p == 1 else FUNCTIONS[key]["tex"] % f"{p:g}"
        else:
            tex = FUNCTIONS[key]["tex"]
        self.formula.set_latex(
            rf"\int_{{{start}}}^{{{last + 1}}} {tex}\,dx = {lower:.4f}\ \leq\ S_{{{last}}} = {s:.4f}"
            rf"\ \leq\ {upper:.4f}")
        self.readout.setText(self._verdict(key, p, start))

    @staticmethod
    def _verdict(key, p, start):
        tail = improper_integral(key, start, p)
        first = float(f(key, start, p))
        if tail is not None:
            return (f"The integral from {start} to ∞ is finite ({tail:.4g}), so every partial sum is "
                    f"at most {first:.4g} + {tail:.4g} = {first + tail:.4g}. The sums increase but are "
                    f"capped: the series converges (to {series_sum(key, p):.4g}, not to the integral).")
        return (f"The integral from {start} to ∞ is infinite, and every partial sum is bigger than "
                "an integral that grows without bound: the series diverges too.")


if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    w = IntegralTest()
    w.resize(1200, 800)
    w.show()
    sys.exit(app.exec())
