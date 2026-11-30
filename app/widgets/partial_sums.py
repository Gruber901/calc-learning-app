"""Partial sums: the terms aₙ (top) and the running total Sₙ (bottom) of a series.

The point is the difference between "the terms go to 0" and "the sum settles": the
harmonic series passes the first and still climbs forever, while 1/n² levels off.
Geometric and p-series get a slider for r or p, so you can move across the line
between converging and diverging. The math (terms, partial_sums, series_sum) is plain
numpy with no Qt, so it can be tested on its own.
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
# key -> label, the slider it uses (None, "r" or "p") and the series as TeX.
SERIES = {
    "geometric": {"label": "Geometric series", "param": "r", "tex": r"\sum_{n=1}^{N} r^{n-1}"},
    "p": {"label": "p-series", "param": "p", "tex": r"\sum_{n=1}^{N} \frac{1}{n^{p}}"},
    "harmonic": {"label": "Harmonic series", "param": None, "tex": r"\sum_{n=1}^{N} \frac{1}{n}"},
    "alternating": {"label": "Alternating harmonic", "param": None,
                    "tex": r"\sum_{n=1}^{N} \frac{(-1)^{n+1}}{n}"},
    "telescoping": {"label": "Telescoping: 1/(n(n+1))", "param": None,
                    "tex": r"\sum_{n=1}^{N} \frac{1}{n(n+1)}"},
    "nth-term": {"label": "n/(n+1): terms go to 1", "param": None,
                 "tex": r"\sum_{n=1}^{N} \frac{n}{n+1}"},
}
# slider range, step and starting value for each parameter
PARAMS = {"r": (-1.2, 1.2, 0.05, 0.5), "p": (0.5, 3.0, 0.1, 2.0)}
# --- DATA END ---

N_MAX = 200
CANVAS_MAX_W = 760


# ---------------------------------------------------------------- math (no Qt)
def terms(key, n, param=None):
    """aₙ for n = 1, 2, … (an array of n)."""
    n = np.asarray(n, dtype=float)
    if key == "geometric":
        return float(param) ** (n - 1)
    if key == "p":
        return 1 / n ** param
    if key == "harmonic":
        return 1 / n
    if key == "alternating":
        return (-1.0) ** (n + 1) / n
    if key == "telescoping":
        return 1 / (n * (n + 1))
    if key == "nth-term":
        return n / (n + 1)
    raise KeyError(key)


def partial_sums(key, count, param=None):
    """[S₁, …, S_count]."""
    return np.cumsum(terms(key, np.arange(1, count + 1), param))


def zeta(p, cutoff=1000):
    """Σ 1/nᵖ for p > 1: the first `cutoff` terms plus the Euler–Maclaurin estimate of the
    tail (accurate to well under 1e-9 for p ≥ 1.1)."""
    n = np.arange(1, cutoff, dtype=float)
    head = float(np.sum(n ** -p))
    c = float(cutoff)
    return head + c ** (1 - p) / (p - 1) + 0.5 * c ** -p + p * c ** (-p - 1) / 12


def series_sum(key, param=None):
    """The sum of the whole series, or None if it diverges."""
    if key == "geometric":
        return 1 / (1 - param) if abs(param) < 1 else None
    if key == "p":
        return zeta(param) if param > 1 else None
    if key == "alternating":
        return math.log(2)
    if key == "telescoping":
        return 1.0
    return None                                          # harmonic, nth-term


# ---------------------------------------------------------------- widget
class PartialSums(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)
        self._keys = list(SERIES)

        self.series_box = QComboBox()
        self.series_box.addItems([SERIES[k]["label"] for k in self._keys])
        self.param_slider = QSlider(Qt.Horizontal)
        self.n_slider = QSlider(Qt.Horizontal)
        self.n_slider.setRange(1, N_MAX)
        self.n_slider.setValue(20)
        self.param_name, self.param_label, self.n_label = QLabel(), QLabel(), QLabel()
        self.note = QLabel(
            "Top: the terms aₙ. Bottom: the partial sums Sₙ, adding one term at a time. "
            "The terms going to 0 is not enough: the harmonic series still climbs forever, "
            "just slowly. A series converges only when Sₙ levels off.")
        self.note.setWordWrap(True)

        self.fig = Figure(tight_layout=True)
        self.ax_terms = self.fig.add_subplot(211)
        self.ax_sums = self.fig.add_subplot(212, sharex=self.ax_terms)
        self.canvas = FigureCanvasQTAgg(self.fig)
        self.canvas.setMaximumWidth(CANVAS_MAX_W)

        self.formula = FormulaView()
        self.readout = QLabel()
        self.readout.setAlignment(Qt.AlignCenter)
        self.readout.setWordWrap(True)

        panel = QWidget()
        side = QVBoxLayout(panel)
        side.setContentsMargins(0, 0, 0, 0)
        side.addWidget(self.series_box)
        self.param_box = QWidget()
        pb = QVBoxLayout(self.param_box)
        pb.setContentsMargins(0, 0, 0, 0)
        pb.addLayout(self._control(self.param_name, self.param_slider, self.param_label))
        side.addWidget(self.param_box)
        side.addLayout(self._control(QLabel("Terms added (N)"), self.n_slider, self.n_label))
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

        self.series_box.currentIndexChanged.connect(self._series_changed)
        self.param_slider.valueChanged.connect(self.redraw)
        self.n_slider.valueChanged.connect(self.redraw)
        self._series_changed(0)

    @staticmethod
    def _control(name_label, slider, value_label):
        box = QVBoxLayout()
        header = QHBoxLayout()
        header.addWidget(name_label)
        header.addStretch()
        header.addWidget(value_label)
        box.addLayout(header)
        box.addWidget(slider)
        return box

    def _series_changed(self, index):
        self._key = self._keys[index]
        name = SERIES[self._key]["param"]
        self.param_box.setVisible(name is not None)
        if name:
            lo, hi, step, start = PARAMS[name]
            self._param = (name, lo, step)
            self.param_name.setText("Ratio (r)" if name == "r" else "Power (p)")
            self.param_slider.blockSignals(True)
            self.param_slider.setRange(0, round((hi - lo) / step))
            self.param_slider.setValue(round((start - lo) / step))
            self.param_slider.blockSignals(False)
        self.redraw()

    def param(self):
        if SERIES[self._key]["param"] is None:
            return None
        _, lo, step = self._param
        return round(lo + self.param_slider.value() * step, 10)

    def redraw(self, *_):
        key, p = self._key, self.param()
        count = self.n_slider.value()
        self.n_label.setText(str(count))
        if p is not None:
            self.param_label.setText(f"{p:g}")

        n = np.arange(1, count + 1)
        a = terms(key, n, p)
        s = np.cumsum(a)
        total = series_sum(key, p)

        bar = dict(color=PALETTE["figure_fill"], edgecolor=PALETTE["figure_ray"], linewidth=0.8)
        ax = self.ax_terms
        ax.clear()
        ax.bar(n, a, width=0.7 if count <= 60 else 0.9, **bar)
        ax.axhline(0, color="gray", lw=0.8)
        ax.set_ylabel("aₙ")
        ax.grid(alpha=0.25)

        ax = self.ax_sums
        ax.clear()
        size = max(1.5, 5 - count / 50)
        ax.plot(n, s, "-o", color=PALETTE["figure_sin"], lw=1.8, ms=size)
        if total is not None:
            ax.axhline(total, color=PALETTE["figure_cos"], lw=1.5, ls="--")
            ax.annotate(f"sum = {total:.4g}", xy=(1, total), xycoords=("axes fraction", "data"),
                        xytext=(-4, -4), textcoords="offset points", ha="right", va="top",
                        color=PALETTE["figure_cos"], fontsize=10)
        elif key == "harmonic":                       # the pace it grows at: about ln N + 0.577
            xs = np.linspace(1, count, 200)
            ax.plot(xs, np.log(xs) + 0.5772, color="#9aa5b1", lw=1.2, ls="--", label="ln N + 0.577")
            ax.legend(loc="lower right", frameon=False, fontsize=9)
        ax.axhline(0, color="gray", lw=0.8)
        ax.set_ylabel("Sₙ")
        ax.set_xlabel("n")
        ax.xaxis.set_major_locator(MaxNLocator(integer=True))
        ax.grid(alpha=0.25)
        if total is not None and np.all(np.isfinite(s)):   # keep the sum line in view
            lo, hi = min(float(s.min()), total, 0), max(float(s.max()), total)
            pad = 0.08 * ((hi - lo) or 1)
            ax.set_ylim(lo - pad, hi + pad)
        self.canvas.draw_idle()

        tex = SERIES[key]["tex"]
        if p is not None:
            tex = tex.replace("{p}", f"{{{p:g}}}") if key == "p" else tex.replace("r^", f"({p:g})^")
        self.formula.set_latex(rf"S_{{{count}}} = {tex.replace('{N}', '{' + str(count) + '}')} = {s[-1]:.5g}")
        self.readout.setText(self._verdict(key, p, a, s, total))

    @staticmethod
    def _verdict(key, p, a, s, total):
        last_term = abs(float(a[-1]))
        if total is not None:
            gap = abs(total - float(s[-1]))
            return (f"Converges to {total:.6g}. After {len(s)} terms the partial sum is "
                    f"{gap:.2g} away; adding more terms closes the gap.")
        if key == "geometric":
            return (f"|r| = {abs(p):g} ≥ 1, so the terms never shrink to 0 and the partial sums "
                    "can't settle: it diverges.")
        if key == "nth-term":
            return "The terms go to 1, not 0, so each step adds almost 1 and Sₙ climbs forever: it diverges."
        if key == "p" and p > 1 - 1e-9:
            return ("p = 1 is the harmonic series: the terms go to 0, but Sₙ grows like ln N without "
                    "bound. It diverges.")
        return (f"The terms shrink (the last is {last_term:.3g}), but Sₙ keeps growing without bound: "
                "it diverges. Slow growth is still growth.")


if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    w = PartialSums()
    w.resize(1100, 800)
    w.show()
    sys.exit(app.exec())
