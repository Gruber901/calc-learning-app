"""Arc length: approximate a curve with n straight chords and compare to the exact length.

The math (polyline_length, arc_length) is plain numpy with no Qt, so it can be tested
on its own. The exact length is the integral L = ∫ √(1 + f′(x)²) dx, done with
Gauss-Legendre quadrature on many small pieces (numpy only, no scipy);
surface_area.py reuses `integrate`.
"""
import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QComboBox, QHBoxLayout, QLabel, QSlider,
                               QVBoxLayout, QWidget)

from app.widgets.formula_view import FormulaView
from app.widgets.layout import scrolling_panel

# --- DATA START ---
# f, d1 = the curve and its derivative; lo, hi = how far the a/b sliders reach;
# a, b = the starting interval; d1_tex = f′(x) as it prints in the formula.
CURVES = [
    {"label": "y = x", "f": lambda x: x, "d1": lambda x: np.ones_like(x),
     "lo": 0, "hi": 3, "a": 0, "b": 2, "d1_tex": "1"},
    {"label": "y = x²", "f": lambda x: x ** 2, "d1": lambda x: 2 * x,
     "lo": -2, "hi": 2, "a": 0, "b": 2, "d1_tex": "2x"},
    {"label": "y = x√x  (x^3/2)", "f": lambda x: x ** 1.5, "d1": lambda x: 1.5 * np.sqrt(x),
     "lo": 0, "hi": 3, "a": 0, "b": 2, "d1_tex": r"\frac{3}{2}\sqrt{x}"},
    {"label": "y = sin x", "f": np.sin, "d1": np.cos,
     "lo": 0, "hi": 6.25, "a": 0, "b": 3, "d1_tex": r"\cos x"},
    {"label": "y = cosh x", "f": np.cosh, "d1": np.sinh,
     "lo": -2, "hi": 2, "a": -1, "b": 1, "d1_tex": r"\sinh x"},
]
# --- DATA END ---

SCALE = 20             # slider ticks per unit: a and b snap to 0.05
GAP = 0.25             # a and b stay at least this far apart
N_MAX = 60
CANVAS_MAX_W = 760
CHORD, CURVE = "#d62728", "#9aa5b1"


# ---------------------------------------------------------------- math (no Qt)
def polyline_length(f, a, b, n):
    """Total length of n equal-width chords joining points on y = f(x) from a to b."""
    xs = np.linspace(a, b, n + 1)
    ys = f(xs)
    return float(np.sum(np.hypot(np.diff(xs), np.diff(ys))))


def integrate(g, a, b, pieces=200, order=8):
    """∫ₐᵇ g(x) dx by composite Gauss-Legendre: `order` points on each of `pieces`
    sub-intervals. Accurate to ~1e-12 for smooth g, and never evaluates g at a or b."""
    nodes, weights = np.polynomial.legendre.leggauss(order)
    edges = np.linspace(a, b, pieces + 1)
    half = np.diff(edges) / 2
    mids = (edges[:-1] + edges[1:]) / 2
    x = mids[:, None] + half[:, None] * nodes[None, :]
    return float(np.sum(half[:, None] * weights * g(x)))


def arc_length(d1, a, b):
    """L = ∫ₐᵇ √(1 + f′(x)²) dx."""
    return integrate(lambda x: np.sqrt(1 + d1(x) ** 2), a, b)


# ---------------------------------------------------------------- widget
class ArcLength(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        # --- controls
        self.curve_box = QComboBox()
        self.curve_box.addItems([c["label"] for c in CURVES])
        self.a_slider, self.b_slider = QSlider(Qt.Horizontal), QSlider(Qt.Horizontal)
        self.n_slider = QSlider(Qt.Horizontal)
        self.n_slider.setRange(1, N_MAX)
        self.n_slider.setValue(4)
        self.a_label, self.b_label, self.n_label = QLabel(), QLabel(), QLabel()
        self.note = QLabel(
            "Each red chord is a straight hypotenuse √(Δx² + Δy²). "
            "Raise n and the chords hug the curve, so their total length "
            "closes in on the exact arc length.")
        self.note.setWordWrap(True)

        self.fig = Figure(tight_layout=True)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasQTAgg(self.fig)
        self.canvas.setMaximumWidth(CANVAS_MAX_W)

        self.formula = FormulaView()
        self.readout = QLabel()
        self.readout.setAlignment(Qt.AlignCenter)

        # --- layout: controls left, plot right, formula and readout across the bottom
        panel = QWidget()
        side = QVBoxLayout(panel)
        side.setContentsMargins(0, 0, 0, 0)
        side.addWidget(self.curve_box)
        side.addLayout(self._control("Start (a)", self.a_slider, self.a_label))
        side.addLayout(self._control("Stop (b)", self.b_slider, self.b_label))
        side.addLayout(self._control("Chords (n)", self.n_slider, self.n_label))
        side.addSpacing(12)
        side.addWidget(self.note)
        side.addStretch()

        top = QHBoxLayout()
        top.addWidget(scrolling_panel(panel, 260))
        top.addStretch()
        top.addWidget(self.canvas, stretch=1)
        top.addStretch()

        layout = QVBoxLayout(self)
        layout.addLayout(top, stretch=1)
        layout.addWidget(self.formula)
        layout.addWidget(self.readout)

        # --- signals
        self.curve_box.currentIndexChanged.connect(self._curve_changed)
        self.a_slider.valueChanged.connect(self._a_changed)
        self.b_slider.valueChanged.connect(self._b_changed)
        self.n_slider.valueChanged.connect(self.redraw)

        self._curve_changed(0)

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

    # ---------- sliders (a and b in ticks of 1/SCALE, kept GAP apart)
    def _set_quietly(self, slider, value):
        slider.blockSignals(True)
        slider.setValue(value)
        slider.blockSignals(False)

    def _curve_changed(self, index):
        self._c = c = CURVES[index]
        for s in (self.a_slider, self.b_slider):
            s.blockSignals(True)             # no redraw per setRange
            s.setRange(int(round(c["lo"] * SCALE)), int(round(c["hi"] * SCALE)))
            s.blockSignals(False)
        self._set_quietly(self.a_slider, int(round(c["a"] * SCALE)))
        self._set_quietly(self.b_slider, int(round(c["b"] * SCALE)))
        self.redraw()

    def _a_changed(self, value):
        limit = self.b_slider.value() - int(GAP * SCALE)
        if value > limit:
            self._set_quietly(self.a_slider, limit)
        self.redraw()

    def _b_changed(self, value):
        limit = self.a_slider.value() + int(GAP * SCALE)
        if value < limit:
            self._set_quietly(self.b_slider, limit)
        self.redraw()

    # ---------- drawing
    def redraw(self, *_):
        c = self._c
        a, b = self.a_slider.value() / SCALE, self.b_slider.value() / SCALE
        n = self.n_slider.value()
        self.a_label.setText(f"{a:.2f}")
        self.b_label.setText(f"{b:.2f}")
        self.n_label.setText(str(n))

        approx = polyline_length(c["f"], a, b, n)
        exact = arc_length(c["d1"], a, b)

        ax = self.ax
        ax.clear()
        xs = np.linspace(c["lo"], c["hi"], 400)
        ax.plot(xs, c["f"](xs), color=CURVE, lw=1.5, ls="--")          # whole curve, faint
        xi = np.linspace(a, b, 400)
        ax.plot(xi, c["f"](xi), color="#2c3e50", lw=3, alpha=0.5)      # the measured piece
        px = np.linspace(a, b, n + 1)
        ax.plot(px, c["f"](px), color=CHORD, lw=2, marker="o",
                ms=max(2.5, 7 - n / 10), zorder=5)
        ax.axhline(0, color="gray", lw=0.8)
        ax.axvline(0, color="gray", lw=0.8)
        ax.set_aspect("equal", adjustable="datalim")    # true lengths: 1 unit is 1 unit both ways
        ax.grid(alpha=0.25)
        ax.set_xlabel("x")
        self.canvas.draw_idle()

        self.formula.set_latex(
            rf"L = \int_{{{a:g}}}^{{{b:g}}} \sqrt{{1 + ({c['d1_tex']})^2}}\,dx"
            rf" \approx {exact:.4f}")
        diff = exact - approx
        self.readout.setText(
            f"{n} chord{'s' if n > 1 else ''}: {approx:.4f}     exact arc length: {exact:.4f}     "
            f"short by {diff:.4f} ({100 * diff / exact:.2f}%)")


if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    w = ArcLength()
    w.resize(1100, 750)
    w.show()
    sys.exit(app.exec())
