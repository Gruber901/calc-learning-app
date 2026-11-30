"""Taylor polynomial builder: y = f(x) and its degree-n Taylor polynomial Pₙ about a.

Raise n and Pₙ hugs f over a wider stretch; click or drag on the plot to move the
center a. The green band marks where Pₙ is within the tolerance of f. For functions
whose series has a finite radius R, dashed lines mark a − R and a + R: past them no
degree helps. Coefficients come from app/widgets/series_math.py (no Qt);
good_interval is plain numpy, so it can be tested on its own.
"""
import math

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QComboBox, QHBoxLayout, QLabel, QSlider,
                               QVBoxLayout, QWidget)

from app.styles import PALETTE
from app.widgets import series_math
from app.widgets.formula_view import FormulaView
from app.widgets.layout import scrolling_panel

# --- DATA START ---
# series_math name -> dropdown label, x and y view, and the range the center a can move in.
FUNCTIONS = {
    "e^x": {"label": "e^x", "x": (-4, 4), "y": (-2, 12), "a": (-3, 3)},
    "sin(x)": {"label": "sin x", "x": (-8, 8), "y": (-3, 3), "a": (-6, 6)},
    "cos(x)": {"label": "cos x", "x": (-8, 8), "y": (-3, 3), "a": (-6, 6)},
    "ln(1+x)": {"label": "ln(1 + x)", "x": (-1, 4), "y": (-4, 3), "a": (-0.5, 3)},
    "1/(1-x)": {"label": "1/(1 − x)", "x": (-3, 1.6), "y": (-3, 8), "a": (-2, 0.7)},
    "arctan(x)": {"label": "arctan x", "x": (-4, 4), "y": (-3, 3), "a": (-2, 2)},
}
TOLERANCES = [0.5, 0.1, 0.01, 0.001]
# --- DATA END ---

N_MAX = 15
A_STEP = 0.05          # the center slider moves in steps of 0.05 (so a = 0 is always reachable)
CANVAS_MAX_W = 820


# ---------------------------------------------------------------- math (no Qt)
def good_interval(name, a, n, tol, xs):
    """(lo, hi): the stretch of xs around a where |f − Pₙ| < tol, or None if even a is
    outside (never happens, since Pₙ(a) = f(a))."""
    f = series_math.FUNCTIONS[name][0]
    with np.errstate(all="ignore"):
        err = np.abs(f(xs) - series_math.taylor_poly(name, a, n, xs))
    ok = np.isfinite(err) & (err < tol)
    i = int(np.argmin(np.abs(xs - a)))
    if not ok[i]:
        return None
    lo = i
    while lo > 0 and ok[lo - 1]:
        lo -= 1
    hi = i
    while hi < len(xs) - 1 and ok[hi + 1]:
        hi += 1
    return float(xs[lo]), float(xs[hi])


def poly_tex(name, a, n, terms=4):
    """Pₙ(x) written out, first few terms with rounded coefficients."""
    coeffs = series_math.coefficients(name, a, n)
    shift = "x" if abs(a) < 1e-9 else (f"(x - {a:g})" if a > 0 else f"(x + {-a:g})")
    parts = []
    for k, c in enumerate(coeffs):
        if abs(c) < 1e-12:
            continue
        mag = f"{abs(c):.4g}"
        if k == 0:
            body = mag
        else:
            power = shift if k == 1 else (f"{shift}^{{{k}}}" if shift == "x" else f"{shift}^{{{k}}}")
            body = power if mag == "1" else f"{mag}\\,{power}"
        parts.append(("-" if c < 0 else "+", body))
        if len(parts) == terms:
            break
    if not parts:
        return f"P_{{{n}}}(x) = 0"
    sign, body = parts[0]
    out = ("-" if sign == "-" else "") + body
    for sign, body in parts[1:]:
        out += f" {sign} {body}"
    shown = sum(1 for c in coeffs if abs(c) >= 1e-12)
    if shown > terms:
        out += r" + \ldots"
    return f"P_{{{n}}}(x) = {out}"


# ---------------------------------------------------------------- widget
class TaylorBuilder(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._names = list(FUNCTIONS)

        self.f_box = QComboBox()
        self.f_box.addItems([FUNCTIONS[k]["label"] for k in self._names])
        self.n_slider = QSlider(Qt.Horizontal)
        self.n_slider.setRange(0, N_MAX)
        self.n_slider.setValue(3)
        self.a_slider = QSlider(Qt.Horizontal)
        self.tol_slider = QSlider(Qt.Horizontal)
        self.tol_slider.setRange(0, len(TOLERANCES) - 1)
        self.tol_slider.setValue(1)
        self.n_label, self.a_label, self.tol_label = QLabel(), QLabel(), QLabel()
        self.note = QLabel(
            "The dashed curve is the Taylor polynomial Pₙ about the center a (the dot). "
            "It matches f's value and first n derivatives there.\n\n"
            "Raise the degree n and the green band, where Pₙ is within the tolerance of f, "
            "grows. Click or drag on the plot to move the center.\n\n"
            "For ln(1 + x), 1/(1 − x) and arctan x the band stops growing at the dashed "
            "lines a ± R: outside the radius of convergence, more terms make it worse.")
        self.note.setWordWrap(True)

        self.fig = Figure(tight_layout=True)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasQTAgg(self.fig)
        self.canvas.setMaximumWidth(CANVAS_MAX_W)
        self.canvas.mpl_connect("button_press_event", self._drag)
        self.canvas.mpl_connect("motion_notify_event", self._drag)

        self.formula = FormulaView()
        self.readout = QLabel()
        self.readout.setAlignment(Qt.AlignCenter)
        self.readout.setWordWrap(True)

        panel = QWidget()
        side = QVBoxLayout(panel)
        side.setContentsMargins(0, 0, 0, 0)
        side.addWidget(self.f_box)
        side.addLayout(self._control("Degree (n)", self.n_slider, self.n_label))
        side.addLayout(self._control("Center (a)", self.a_slider, self.a_label))
        side.addLayout(self._control("Tolerance", self.tol_slider, self.tol_label))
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
        for s in (self.n_slider, self.a_slider, self.tol_slider):
            s.valueChanged.connect(self.redraw)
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

    # ---------- center a: slider position <-> value
    def center(self):
        lo, _ = FUNCTIONS[self._name]["a"]
        return round(lo + self.a_slider.value() * A_STEP, 2)

    def _set_center(self, a):
        lo, hi = FUNCTIONS[self._name]["a"]
        a = min(max(a, lo), hi)
        self.a_slider.setValue(round((a - lo) / A_STEP))

    def _function_changed(self, index):
        self._name = self._names[index]
        lo, hi = FUNCTIONS[self._name]["a"]
        self.a_slider.blockSignals(True)
        self.a_slider.setRange(0, round((hi - lo) / A_STEP))
        self._set_center(0.0)
        self.a_slider.blockSignals(False)
        self.redraw()

    def _drag(self, event):
        if event.inaxes is self.ax and event.button == 1 and event.xdata is not None:
            self._set_center(event.xdata)

    def redraw(self, *_):
        name, cfg = self._name, FUNCTIONS[self._name]
        n, a = self.n_slider.value(), self.center()
        tol = TOLERANCES[self.tol_slider.value()]
        self.n_label.setText(str(n))
        self.a_label.setText(f"{a:g}")
        self.tol_label.setText(f"{tol:g}")

        f, tex = series_math.FUNCTIONS[name][:2]
        x0, x1 = cfg["x"]
        y0, y1 = cfg["y"]
        xs = np.linspace(x0, x1, 1200)
        with np.errstate(all="ignore"):
            ys = f(xs)
        ys = np.where(np.isfinite(ys) & (ys > y0 - 5 * (y1 - y0)) & (ys < y1 + 5 * (y1 - y0)), ys, np.nan)
        poly = series_math.taylor_poly(name, a, n, xs)
        good = good_interval(name, a, n, tol, xs)

        ax = self.ax
        ax.clear()
        if good:
            ax.axvspan(*good, color="#d8efd9", zorder=0)
        radius = series_math.radius(name, a)
        if math.isfinite(radius):
            for edge in (a - radius, a + radius):
                if x0 < edge < x1:
                    ax.axvline(edge, color=PALETTE["figure_axis"], lw=1.2, ls="--", zorder=1)
        ax.axhline(0, color="gray", lw=0.8)
        ax.axvline(0, color="gray", lw=0.8)
        ax.plot(xs, ys, color="#2c3e50", lw=2.6, label=f"$y = {tex}$", zorder=3)
        ax.plot(xs, poly, color=PALETTE["figure_sin"], lw=2, ls="--", label=f"$P_{{{n}}}$", zorder=4)
        ax.plot([a], [float(f(np.array(a)))], "o", color=PALETTE["figure_sin"], ms=8, zorder=5)
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.grid(alpha=0.25)
        ax.set_xlabel("x")
        ax.legend(loc="upper left", frameon=False, fontsize=12)
        self.canvas.draw_idle()

        self.formula.set_latex(poly_tex(name, a, n))
        self.readout.setText(self._verdict(name, a, n, tol, good, radius))

    @staticmethod
    def _verdict(name, a, n, tol, good, radius):
        where = f"for x from {good[0]:.2f} to {good[1]:.2f}" if good else "only at the center"
        text = f"P{n} is within {tol:g} of f {where}."
        if math.isfinite(radius):
            text += (f" The series about {a:g} has radius R = {radius:.3g}, so it can only match f "
                     f"between {a - radius:.2f} and {a + radius:.2f}, however big n gets.")
        else:
            text += " This series converges for every x: raise n and the band keeps growing."
        return text


if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    w = TaylorBuilder()
    w.resize(1150, 800)
    w.show()
    sys.exit(app.exec())
