"""Sequence plot: dots aₙ against n, the limit L, and an ε-band around it.

Pick ε with the slider and the graph marks N, the last term outside the band: every
term after N stays within ε of L. That is the definition of lim aₙ = L, made visible.
The math (band_index) is plain numpy with no Qt, so it can be tested on its own.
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
from app.widgets.formula_view import FormulaView
from app.widgets.layout import scrolling_panel

# --- DATA START ---
# a = aₙ as a function of an array of n; L = the limit (None: there isn't one, and the
# band is drawn around `guess` instead); tex = aₙ for the formula; show = terms drawn at first.
SEQUENCES = [
    {"label": "aₙ = 1/n", "a": lambda n: 1 / n, "L": 0.0, "tex": r"\frac{1}{n}", "L_tex": "0", "show": 30},
    {"label": "aₙ = n/(n+1)", "a": lambda n: n / (n + 1), "L": 1.0, "tex": r"\frac{n}{n+1}", "L_tex": "1", "show": 30},
    {"label": "aₙ = (−1)ⁿ/n", "a": lambda n: (-1.0) ** n / n, "L": 0.0, "tex": r"\frac{(-1)^n}{n}", "L_tex": "0", "show": 30},
    {"label": "aₙ = sin(n)/n", "a": lambda n: np.sin(n) / n, "L": 0.0, "tex": r"\frac{\sin n}{n}", "L_tex": "0", "show": 40},
    {"label": "aₙ = (0.8)ⁿ", "a": lambda n: 0.8 ** n, "L": 0.0, "tex": r"(0.8)^n", "L_tex": "0", "show": 30},
    {"label": "aₙ = n^(1/n)", "a": lambda n: n ** (1 / n), "L": 1.0, "tex": r"n^{1/n}", "L_tex": "1", "show": 60},
    {"label": "aₙ = (1 + 1/n)ⁿ", "a": lambda n: (1 + 1 / n) ** n, "L": math.e, "tex": r"\left(1 + \frac{1}{n}\right)^n", "L_tex": "e", "show": 40},
    {"label": "aₙ = (−1)ⁿ  (no limit)", "a": lambda n: (-1.0) ** n, "L": None, "guess": 1.0, "tex": r"(-1)^n", "L_tex": "1", "show": 20},
]
EPSILONS = [0.5, 0.3, 0.2, 0.1, 0.05, 0.02, 0.01, 0.005, 0.002, 0.001]
# --- DATA END ---

HORIZON = 100_000      # how far band_index looks for terms outside the band
SHOW_MAX = 400
CANVAS_MAX_W = 760


# ---------------------------------------------------------------- math (no Qt)
def band_index(a, L, eps, horizon=HORIZON):
    """N such that |aₙ − L| < ε for every n > N (N = 0 if all terms are inside), checked
    up to `horizon`. None if terms are still outside near the horizon: no N exists."""
    n = np.arange(1, horizon + 1, dtype=float)
    outside = np.nonzero(np.abs(a(n) - L) >= eps)[0]
    if outside.size == 0:
        return 0
    last = int(outside[-1]) + 1
    return None if last > horizon * 0.9 else last


# ---------------------------------------------------------------- widget
class SequencePlot(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        self.seq_box = QComboBox()
        self.seq_box.addItems([s["label"] for s in SEQUENCES])
        self.eps_slider = QSlider(Qt.Horizontal)
        self.eps_slider.setRange(0, len(EPSILONS) - 1)
        self.eps_slider.setValue(3)
        self.show_slider = QSlider(Qt.Horizontal)
        self.show_slider.setRange(10, SHOW_MAX)
        self.eps_label, self.show_label = QLabel(), QLabel()
        self.note = QLabel(
            "The shaded band is everything within ε of the limit L. Shrink ε and the band "
            "narrows, so more terms fall outside it, but there is always a last one: N. "
            "Every term after N stays inside. That's what lim aₙ = L means.\n\n"
            "Red: outside the band. Grey: inside, but not for good yet. Blue: after N.")
        self.note.setWordWrap(True)

        self.fig = Figure(tight_layout=True)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasQTAgg(self.fig)
        self.canvas.setMaximumWidth(CANVAS_MAX_W)

        self.formula = FormulaView()
        self.readout = QLabel()
        self.readout.setAlignment(Qt.AlignCenter)
        self.readout.setWordWrap(True)

        panel = QWidget()
        side = QVBoxLayout(panel)
        side.setContentsMargins(0, 0, 0, 0)
        side.addWidget(self.seq_box)
        side.addLayout(self._control("Band width (ε)", self.eps_slider, self.eps_label))
        side.addLayout(self._control("Terms shown", self.show_slider, self.show_label))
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

        self.seq_box.currentIndexChanged.connect(self._sequence_changed)
        self.eps_slider.valueChanged.connect(self.redraw)
        self.show_slider.valueChanged.connect(self.redraw)
        self._sequence_changed(0)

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

    def _sequence_changed(self, index):
        self._s = SEQUENCES[index]
        self.show_slider.blockSignals(True)
        self.show_slider.setValue(self._s["show"])
        self.show_slider.blockSignals(False)
        self.redraw()

    def redraw(self, *_):
        s = self._s
        eps = EPSILONS[self.eps_slider.value()]
        shown = self.show_slider.value()
        has_limit = s["L"] is not None
        center = s["L"] if has_limit else s["guess"]
        big_n = band_index(s["a"], center, eps)
        self.eps_label.setText(f"{eps:g}")
        self.show_label.setText(str(shown))

        n = np.arange(1, shown + 1, dtype=float)
        vals = s["a"](n)
        inside = np.abs(vals - center) < eps
        after = n > big_n if big_n is not None else np.zeros_like(inside)

        ax = self.ax
        ax.clear()
        band = PALETTE["figure_fill"]
        ax.axhspan(center - eps, center + eps, color=band, zorder=0)
        ax.axhline(center, color=PALETTE["figure_cos"], lw=1.5, ls="--", zorder=1)
        ax.axhline(0, color="gray", lw=0.8, zorder=1)
        size = max(2.5, 7 - shown / 40)
        # terms past N in blue, the rest in red (outside the band) or grey (inside, but not for good yet)
        ax.plot(n[after], vals[after], "o", color=PALETTE["figure_ray"], ms=size, zorder=3)
        early = ~after
        ax.plot(n[early & ~inside], vals[early & ~inside], "o", color=PALETTE["figure_sin"], ms=size, zorder=3)
        ax.plot(n[early & inside], vals[early & inside], "o", color="#9aa5b1", ms=size, zorder=3)
        if big_n is not None and 0 < big_n <= shown:
            ax.axvline(big_n + 0.5, color=PALETTE["figure_axis"], lw=1.2, ls=":", zorder=2)
            ax.annotate(f"N = {big_n}", xy=(big_n + 0.5, 1), xycoords=("data", "axes fraction"),
                        xytext=(4, -4), textcoords="offset points", va="top", fontsize=11)
        lo = min(float(vals.min()), center - eps)
        hi = max(float(vals.max()), center + eps)
        pad = 0.08 * (hi - lo)
        ax.set_ylim(lo - pad, hi + pad)
        ax.set_xlim(0, shown + 1)
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.set_xlabel("n")
        ax.grid(alpha=0.25)
        self.canvas.draw_idle()

        if has_limit:
            self.formula.set_latex(
                rf"\left|{s['tex']} - {s['L_tex']}\right| < {eps:g}\ \ \mathrm{{for\ every}}\ n > N")
        else:
            self.formula.set_latex(rf"{s['tex']}\ \mathrm{{keeps\ leaving\ any\ band}}")

        if not has_limit:
            self.readout.setText(
                f"Every other term lands at −1, outside the band around {center:g}, so no N exists. "
                "A narrow band around any other number misses terms forever too: there is no limit.")
        elif big_n == 0:
            self.readout.setText(f"Every term is within {eps:g} of L: N = 0.")
        elif big_n > shown:
            self.readout.setText(
                f"N = {big_n:,}: the last term outside the band is past the {shown} shown. "
                "Show more terms, or widen the band.")
        else:
            self.readout.setText(
                f"N = {big_n}: term {big_n} is the last one outside the band; every term after it "
                f"(blue) stays within {eps:g} of L.")


if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    w = SequencePlot()
    w.resize(1100, 750)
    w.show()
    sys.exit(app.exec())
