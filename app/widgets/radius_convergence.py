"""Radius of convergence: where does a power series actually add up to its function?

Top: y = f(x), its partial sum S_N(x), the interval of convergence shaded on the x-axis
(filled dots for endpoints that are in, hollow for ones that aren't) and a marker at the
chosen x. Bottom: the partial sums S_1(x), S_2(x), … at that one x, so you can watch them
settle on f(x) inside the interval, blow up outside it, and do something different at
each endpoint. The math (sums_at, status) is plain numpy with no Qt.
"""
import math

import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QComboBox, QHBoxLayout, QLabel, QSlider,
                               QVBoxLayout, QWidget)

from app.styles import PALETTE
from app.widgets import series_math
from app.widgets.formula_view import FormulaView
from app.widgets.layout import scrolling_panel

# --- DATA START ---
# series_math name (all centered at 0) -> dropdown label, the series as TeX, the interval
# of convergence (lo, hi, lo included?, hi included?), the x view and y view.
SERIES = {
    "1/(1-x)": {"label": "1/(1 − x)  (geometric)", "tex": r"\sum_{n=0}^{N} x^n",
                "interval": (-1, 1, False, False), "x": (-1.5, 1.5), "y": (-3, 8)},
    "ln(1+x)": {"label": "ln(1 + x)", "tex": r"\sum_{n=1}^{N} \frac{(-1)^{n+1}x^n}{n}",
                "interval": (-1, 1, False, True), "x": (-1.5, 1.5), "y": (-4, 3)},
    "arctan(x)": {"label": "arctan x", "tex": r"\sum_{n=0}^{N} \frac{(-1)^n x^{2n+1}}{2n+1}",
                  "interval": (-1, 1, True, True), "x": (-1.5, 1.5), "y": (-2.5, 2.5)},
    "e^x": {"label": "e^x  (R = ∞)", "tex": r"\sum_{n=0}^{N} \frac{x^n}{n!}",
            "interval": (-math.inf, math.inf, True, True), "x": (-3, 3), "y": (-2, 12)},
}
X_STEP = 0.05
# --- DATA END ---

N_MAX = 60
CANVAS_MAX_W = 760


# ---------------------------------------------------------------- math (no Qt)
def sums_at(name, x, count):
    """[S_0(x), S_1(x), …, S_count(x)]: partial sums of the Maclaurin series at one x."""
    c = np.array(series_math.coefficients(name, 0.0, count))
    return np.cumsum(c * float(x) ** np.arange(count + 1))


def status(name, x):
    """'inside', 'outside', 'endpoint in' or 'endpoint out' for this x."""
    lo, hi, lo_in, hi_in = SERIES[name]["interval"]
    if abs(x - lo) < 1e-9:
        return "endpoint in" if lo_in else "endpoint out"
    if abs(x - hi) < 1e-9:
        return "endpoint in" if hi_in else "endpoint out"
    return "inside" if lo < x < hi else "outside"


def interval_text(name):
    lo, hi, lo_in, hi_in = SERIES[name]["interval"]
    if math.isinf(lo):
        return "(−∞, ∞)"
    return f"{'[' if lo_in else '('}{lo:g}, {hi:g}{']' if hi_in else ')'}"


# ---------------------------------------------------------------- widget
class RadiusConvergence(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._names = list(SERIES)

        self.f_box = QComboBox()
        self.f_box.addItems([SERIES[k]["label"] for k in self._names])
        self.x_slider = QSlider(Qt.Horizontal)
        self.n_slider = QSlider(Qt.Horizontal)
        self.n_slider.setRange(1, N_MAX)
        self.n_slider.setValue(10)
        self.x_label, self.n_label = QLabel(), QLabel()
        self.note = QLabel(
            "Top: the function and its partial sum S_N. The green stretch of the x-axis is the "
            "interval of convergence; a filled dot means that endpoint is in, a hollow one that "
            "it isn't.\n\n"
            "Bottom: the partial sums at the one x you picked. Inside the interval they settle on "
            "f(x) (the dashed line). Outside they blow up. Slide x onto an endpoint to see the "
            "cases the ratio test can't decide.")
        self.note.setWordWrap(True)

        self.fig = Figure(tight_layout=True)
        self.ax_f = self.fig.add_subplot(211)
        self.ax_s = self.fig.add_subplot(212)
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
        side.addLayout(self._control("Point (x)", self.x_slider, self.x_label))
        side.addLayout(self._control("Terms (N)", self.n_slider, self.n_label))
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

        self.f_box.currentIndexChanged.connect(self._series_changed)
        self.x_slider.valueChanged.connect(self.redraw)
        self.n_slider.valueChanged.connect(self.redraw)
        self._series_changed(0)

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

    def x(self):
        lo, _ = SERIES[self._name]["x"]
        return round(lo + self.x_slider.value() * X_STEP, 2)

    def set_x(self, x):
        lo, hi = SERIES[self._name]["x"]
        self.x_slider.setValue(round((min(max(x, lo), hi) - lo) / X_STEP))

    def _series_changed(self, index):
        self._name = self._names[index]
        lo, hi = SERIES[self._name]["x"]
        self.x_slider.blockSignals(True)
        self.x_slider.setRange(0, round((hi - lo) / X_STEP))
        self.set_x(0.5)
        self.x_slider.blockSignals(False)
        self.redraw()

    def redraw(self, *_):
        name, cfg = self._name, SERIES[self._name]
        x, count = self.x(), self.n_slider.value()
        self.x_label.setText(f"{x:g}")
        self.n_label.setText(str(count))
        f, tex = series_math.FUNCTIONS[name][:2]
        with np.errstate(all="ignore"):
            fx = float(f(np.array(x)))
        sums = sums_at(name, x, count)
        green, red = "#2e8b57", PALETTE["figure_sin"]

        # --- top: f, S_N, the interval and the chosen x
        ax = self.ax_f
        ax.clear()
        x0, x1 = cfg["x"]
        y0, y1 = cfg["y"]
        xs = np.linspace(x0, x1, 800)
        with np.errstate(all="ignore"):
            ys = f(xs)
        ys = np.where(np.isfinite(ys) & (ys > y0 - 3 * (y1 - y0)) & (ys < y1 + 3 * (y1 - y0)), ys, np.nan)
        ax.plot(xs, ys, color="#2c3e50", lw=2.4, label=f"$y = {tex}$")
        ax.plot(xs, series_math.taylor_poly(name, 0.0, count, xs), color=red, lw=1.8, ls="--",
                label=f"$S_{{{count}}}$")
        lo, hi, lo_in, hi_in = cfg["interval"]
        ax.plot([max(lo, x0), min(hi, x1)], [0, 0], color=green, lw=6, solid_capstyle="butt", zorder=4)
        for edge, inside in ((lo, lo_in), (hi, hi_in)):
            if x0 <= edge <= x1:
                ax.plot([edge], [0], "o", ms=10, zorder=5, mec=green, mew=2.5,
                        mfc=green if inside else "white")
        ax.axvline(x, color=PALETTE["figure_ray"], lw=1.2, ls=":")
        ax.axhline(0, color="gray", lw=0.8)
        ax.set_xlim(x0, x1)
        ax.set_ylim(y0, y1)
        ax.grid(alpha=0.25)
        ax.legend(loc="upper left", frameon=False, fontsize=11)

        # --- bottom: S_0(x) … S_N(x) at the chosen x
        ax = self.ax_s
        ax.clear()
        n = np.arange(count + 1)
        finite = np.isfinite(sums)
        ax.plot(n[finite], sums[finite], "-o", color=red, lw=1.4, ms=max(2, 5 - count / 20))
        if math.isfinite(fx):
            ax.axhline(fx, color=PALETTE["figure_cos"], lw=1.5, ls="--")
        ax.axhline(0, color="gray", lw=0.8)
        ax.set_xlabel("N (terms added)")
        ax.set_ylabel(f"S_N({x:g})")
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.grid(alpha=0.25)
        self.canvas.draw_idle()

        self.formula.set_latex(
            rf"S_{{{count}}}({x:g}) = {cfg['tex'].replace('{N}', '{' + str(count) + '}').replace('x', '(' + f'{x:g}' + ')')}"
            rf" = {sums[-1]:.6g}" if abs(sums[-1]) < 1e9 else rf"S_{{{count}}}({x:g}) \approx {sums[-1]:.3e}")
        self.readout.setText(self._verdict(name, x, fx))

    @staticmethod
    def _verdict(name, x, fx):
        where = status(name, x)
        interval = interval_text(name)
        if where == "inside":
            return (f"x = {x:g} is inside the interval of convergence {interval}: the partial sums "
                    f"settle on f({x:g}) = {fx:.6g}. More terms, closer.")
        if where == "outside":
            target = f" f({x:g}) = {fx:.6g} (the dashed line), but" if math.isfinite(fx) else ""
            return (f"x = {x:g} is outside {interval}:{target} the terms grow, so the partial sums "
                    "never settle. No number of terms helps.")
        if name == "ln(1+x)" and x > 0:
            return ("x = 1 is an endpoint, and it's in: the series becomes 1 − 1/2 + 1/3 − …, which "
                    f"converges (slowly, by the alternating series test) to ln 2 ≈ {math.log(2):.6g}.")
        if name == "ln(1+x)":
            return ("x = −1 is an endpoint, and it's out: the series becomes −(1 + 1/2 + 1/3 + …), "
                    "the harmonic series, which runs off to −∞ (and ln 0 isn't defined anyway).")
        if name == "arctan(x)":
            return (f"x = {x:g} is an endpoint, and it's in: 1 − 1/3 + 1/5 − … converges, slowly, to "
                    f"arctan({x:g}) = {fx:.6g}, which is ±π/4.")
        return (f"x = {x:g} is an endpoint, and it's out: the terms are all ±1 and don't shrink, so "
                "the partial sums never settle.")


if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    w = RadiusConvergence()
    w.resize(1100, 850)
    w.show()
    sys.exit(app.exec())
