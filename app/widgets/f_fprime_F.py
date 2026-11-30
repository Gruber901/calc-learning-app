"""f vs f′ vs F: three stacked plots sharing one x-axis, with a draggable x-marker.

Top    = F(x) = ∫₀ˣ f(t) dt  (the accumulation function)
Middle = f(x)
Bottom = f′(x)

Each plot is the derivative of the one above it, so at the marker the slope of a curve
equals the height of the curve below it. The marker draws that pairing in matching
colors: the tangent to F and the height bar on f are orange, the tangent to f and the
height bar on f′ are purple.
"""
import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QComboBox, QHBoxLayout, QLabel, QSlider,
                               QVBoxLayout, QWidget)

from app.widgets.formula_view import FormulaView
from app.widgets.functions import FUNCTIONS
from app.widgets.layout import scrolling_panel

X_MIN, X_MAX = 0.0, 2 * np.pi
MARKER_MIN = 0.05                    # the marker stops short of 0, where √x has no slope
SCALE = 100                          # slider ticks per unit of x
TANGENT_HALF = 0.7                   # tangent segments run x0 ± this
SLOPE_F, SLOPE_D = "#e8833a", "#8e44ad"   # orange: F′ = f, purple: f′
CURVE = "#2c3e50"
CANVAS_MAX_W = 760                   # keeps the plots from stretching wide on big windows


def accumulation(spec, x):
    """F(x) = ∫₀ˣ f(t) dt, from the antiderivative in functions.py (so F(0) = 0)."""
    x = np.asarray(x, dtype=float)
    return spec["F"](x) - spec["F"](0.0)


def values(spec, x0):
    """(F, f, f′) at one x, as floats."""
    return (float(accumulation(spec, x0)), float(spec["f"](np.float64(x0))),
            float(spec["d1"](np.float64(x0))))


def _limits(ys, xs):
    """y-limits from the curve, ignoring the first sliver of x (√x's f′ blows up at 0)."""
    keep = ys[xs >= 0.3]
    lo, hi = min(0.0, float(keep.min())), max(0.0, float(keep.max()))
    pad = 0.12 * (hi - lo or 1.0)
    return lo - pad, hi + pad


class FFPrimeF(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        # --- controls
        self.func_box = QComboBox()
        self.func_box.addItems(FUNCTIONS.keys())
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(int(MARKER_MIN * SCALE), int(X_MAX * SCALE))
        self.slider.setValue(int(1.5 * SCALE))
        self.x_label = QLabel()
        self.note = QLabel(
            "Each plot is the derivative of the one above it.<br><br>"
            f"<span style='color:{SLOPE_F}'><b>Orange</b></span>: the slope of F "
            "equals the height of f.<br>"
            f"<span style='color:{SLOPE_D}'><b>Purple</b></span>: the slope of f "
            "equals the height of f′.<br><br>"
            "Drag on any plot to move the marker.")
        self.note.setWordWrap(True)

        # --- three stacked plots, one shared x-axis
        self.fig = Figure(tight_layout=True)
        self.axes = self.fig.subplots(3, 1, sharex=True)
        self.canvas = FigureCanvasQTAgg(self.fig)

        self.formula = FormulaView()
        self.readout = QLabel()
        self.readout.setAlignment(Qt.AlignCenter)

        # --- layout: controls left, plots right, formula across the bottom
        panel = QWidget()
        side = QVBoxLayout(panel)
        side.setContentsMargins(0, 0, 0, 0)
        side.addWidget(self.func_box)
        header = QHBoxLayout()
        header.addWidget(QLabel("Marker x"))
        header.addStretch()
        header.addWidget(self.x_label)
        side.addLayout(header)
        side.addWidget(self.slider)
        side.addSpacing(12)
        side.addWidget(self.note)
        side.addStretch()

        top = QHBoxLayout()
        top.addWidget(scrolling_panel(panel, 260))
        self.canvas.setMaximumWidth(CANVAS_MAX_W)
        top.addStretch()
        top.addWidget(self.canvas, stretch=1)
        top.addStretch()

        layout = QVBoxLayout(self)
        layout.addLayout(top, stretch=1)
        layout.addWidget(self.formula)
        layout.addWidget(self.readout)

        # --- signals: dropdown = full redraw, slider / drag = marker only
        self._dragging = False
        self.func_box.currentIndexChanged.connect(self._redraw)
        self.slider.valueChanged.connect(self._update_marker)
        self.canvas.mpl_connect("button_press_event", self._on_press)
        self.canvas.mpl_connect("motion_notify_event", self._on_motion)
        self.canvas.mpl_connect("button_release_event", self._on_release)

        self._redraw()

    # ---------- dragging the marker
    def _move_to(self, event):
        if event.inaxes in self.axes and event.xdata is not None:
            self.slider.setValue(int(round(event.xdata * SCALE)))   # clamps to the range

    def _on_press(self, event):
        if event.button == 1 and event.inaxes in self.axes:
            self._dragging = True
            self._move_to(event)

    def _on_motion(self, event):
        if self._dragging:
            self._move_to(event)

    def _on_release(self, _event):
        self._dragging = False

    # ---------- full redraw (function changed)
    def _redraw(self, *_):
        self._spec = spec = FUNCTIONS[self.func_box.currentText()]
        xs = np.linspace(X_MIN, X_MAX, 600)
        with np.errstate(divide="ignore"):
            curves = (accumulation(spec, xs), spec["f"](xs), spec["d1"](xs) * np.ones_like(xs))
        names = (r"$F(x) = \int_0^x f(t)\,dt$", rf"$f(x) = {spec['f_latex']}$",
                 rf"$f'(x) = {spec['d1_latex']}$")

        self._marker = []
        for ax, ys, name in zip(self.axes, curves, names):
            ax.clear()
            ax.plot(xs, ys, color=CURVE, lw=2)
            ax.axhline(0, color="gray", lw=0.8)
            ax.set_ylim(*_limits(ys, xs))
            ax.set_ylabel(name, fontsize=12, rotation=0, ha="right", va="center",
                          labelpad=12)
            ax.grid(alpha=0.25)
            vline = ax.axvline(0, color="#7f8c8d", ls="--", lw=1)
            (dot,) = ax.plot([], [], "o", color=CURVE, ms=6, zorder=5)
            self._marker.append((vline, dot))
        self.axes[-1].set_xlim(X_MIN, X_MAX)
        self.axes[-1].set_xlabel("x")

        # tangents (on F and f) and height bars (on f and f′), in matching colors
        (self._tan_F,) = self.axes[0].plot([], [], color=SLOPE_F, lw=2.5, zorder=4)
        (self._bar_f,) = self.axes[1].plot([], [], color=SLOPE_F, lw=4, zorder=3,
                                           solid_capstyle="butt")
        (self._tan_f,) = self.axes[1].plot([], [], color=SLOPE_D, lw=2.5, zorder=4)
        (self._bar_d,) = self.axes[2].plot([], [], color=SLOPE_D, lw=4, zorder=3,
                                           solid_capstyle="butt")
        self._update_marker()

    # ---------- cheap redraw (marker moved)
    def _update_marker(self, *_):
        x0 = self.slider.value() / SCALE
        Fv, fv, dv = values(self._spec, x0)
        self.x_label.setText(f"{x0:.2f}")

        for (vline, dot), y in zip(self._marker, (Fv, fv, dv)):
            vline.set_xdata([x0, x0])
            dot.set_data([x0], [y])

        tx = np.array([x0 - TANGENT_HALF, x0 + TANGENT_HALF])
        self._tan_F.set_data(tx, Fv + fv * (tx - x0))      # slope of F is f(x0)
        self._tan_f.set_data(tx, fv + dv * (tx - x0))      # slope of f is f′(x0)
        bar_x = x0 + 0.06                                  # just right of the marker line
        self._bar_f.set_data([bar_x, bar_x], [0, fv])
        self._bar_d.set_data([bar_x, bar_x], [0, dv])
        self.canvas.draw_idle()

        self.formula.set_latex(
            rf"F'({x0:.2f}) = f({x0:.2f}) = {fv:.3f},\qquad f'({x0:.2f}) = {dv:.3f}")
        self.readout.setText(
            f"At x = {x0:.2f}:  F = {Fv:.3f},  slope of F = f = {fv:.3f},  "
            f"slope of f = f′ = {dv:.3f}")


if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    w = FFPrimeF()
    w.resize(1000, 750)
    w.show()
    sys.exit(app.exec())
