"""Area-under-the-curve widget: shaded region between a and b, with sliders."""

import numpy as np
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QApplication, QComboBox, QHBoxLayout, QLabel, QSlider, QVBoxLayout, QWidget,
)
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from fractions import Fraction
from app.widgets.formula_view import FormulaView
from app.widgets.functions import FUNCTIONS 
from app.widgets.layout import scrolling_panel
SCALE = 20                           # 1 tick = 1/20 = 0.05 (smaller step = smoother)
X_MAX = 15                           # the view is 15 units wide
X_MAX_TICKS = X_MAX * SCALE          # 300 ticks
GAP_TICKS = SCALE // 2               # start and stop stay at least 0.5 apart                      # start and stop stay at least 0.5 apart
Y_SHIFT = 2




class AreaPlot(QWidget):          # name kept so your imports don't break
    def __init__(self, parent=None):
        super().__init__(parent)

        # --- widgets ---
        self.func_box = QComboBox()
        self.func_box.addItems(FUNCTIONS.keys())

        self.fig = Figure(tight_layout=True)
        self.ax = self.fig.add_subplot(111)
        self.canvas = FigureCanvasQTAgg(self.fig)

        self.equation = QLabel()
        self.equation.setAlignment(Qt.AlignCenter)
        self.equation.setWordWrap(True)
        self.formula = FormulaView()

        self.start_slider = self._make_slider(0, X_MAX_TICKS, 0, ticks=SCALE)
        self.stop_slider = self._make_slider(0, X_MAX_TICKS, int(round(np.pi * SCALE)), ticks=SCALE)

        self.start_label = QLabel()
        self.stop_label = QLabel()
        self.readout = QLabel()
        self.readout.setAlignment(Qt.AlignCenter)

        # --- layout ---
        # left column: everything that isn't the graph
        panel = QWidget()
        side = QVBoxLayout(panel)
        side.setContentsMargins(0, 0, 0, 0)
        side.addWidget(self.func_box)
        side.addLayout(self._control("Start (a)", self.start_slider, self.start_label))
        side.addLayout(self._control("Stop (b)", self.stop_slider, self.stop_label))
        side.addWidget(self.equation)
        side.addStretch()                       # pushes the controls to the top

        # top row: controls on the left, graph takes all remaining space
        top = QHBoxLayout()
        top.addWidget(scrolling_panel(panel, 260))
        top.addWidget(self.canvas, stretch=1)

        # whole widget: the top row, then the formula and readout across the bottom
        layout = QVBoxLayout(self)
        layout.addLayout(top, stretch=1)        # top row absorbs spare height
        layout.addWidget(self.formula)
        layout.addWidget(self.readout)

        # --- signals ---
        self.func_box.currentIndexChanged.connect(self.redraw)
        self.start_slider.valueChanged.connect(self._start_changed)
        self.stop_slider.valueChanged.connect(self._stop_changed)

        self.redraw(Y_SHIFT)

    # ---------- small builders ----------
    @staticmethod
    def _make_slider(lo, hi, value, ticks=None):
        s = QSlider(Qt.Horizontal)
        s.setRange(lo, hi)
        s.setValue(value)
        if ticks:
            s.setTickPosition(QSlider.TicksBelow)
            s.setTickInterval(ticks)
        return s

    @staticmethod
    def _control(text, slider, value_label):
        box = QVBoxLayout()
        header = QHBoxLayout()                    # "Start (a)  ......  0.0"
        header.addWidget(QLabel(text))
        header.addStretch()
        header.addWidget(value_label)
        box.addLayout(header)
        box.addWidget(slider)                     # slider gets the full panel width below
        return box

    # ---------- keep start < stop ----------
    def _start_changed(self, value):
        limit = self.stop_slider.value() - GAP_TICKS
        if value > limit:
            self.start_slider.blockSignals(True)
            self.start_slider.setValue(max(limit, 0))
            self.start_slider.blockSignals(False)
        self.redraw(Y_SHIFT)

    def _stop_changed(self, value):
        limit = self.start_slider.value() + GAP_TICKS
        if value < limit:
            self.stop_slider.blockSignals(True)
            self.stop_slider.setValue(min(limit, X_MAX_TICKS))
            self.stop_slider.blockSignals(False)
        self.redraw(Y_SHIFT)

    # ---------- drawing: always rebuilt from current slider state ----------
    def redraw(self, y_shift):
        name = self.func_box.currentText()
        spec = FUNCTIONS[name]
        f, F = spec["f"], spec["F"]
        if name == "y = x·sin(x)":
            y_shift = 4
        elif name in ["y = x", "y = x²", "y = √x"]:
            y_shift = 0.2
        elif name == "y = sin(x)":
            y_shift = 1.5

        

        a = self.start_slider.value() / SCALE
        b = self.stop_slider.value() / SCALE

        self.start_label.setText(f"{a:.2f}")
        self.stop_label.setText(f"{b:.2f}")

        exact = float(F(b) - F(a))

        ax = self.ax
        ax.clear()

        # full curve for context
        xs = np.linspace(0, X_MAX, 500)
        ax.plot(xs, f(xs), color="black", linewidth=1.8)

        # shaded region: only between a and b
        xf = np.linspace(a, b, 400)
        yf = f(xf)
        ax.fill_between(xf, yf, 0, where=yf >= 0, interpolate=True,
                        color="tab:blue", alpha=0.5)
        ax.fill_between(xf, yf, 0, where=yf < 0, interpolate=True,
                        color="tab:red", alpha=0.5)

        ax.axvline(a, color="green", linestyle="--", linewidth=1.2)
        ax.axvline(b, color="green", linestyle="--", linewidth=1.2)
        ax.axhline(0, color="gray", linewidth=0.8)

        ax.set_xlim(-0.2, X_MAX + 0.2)       # x: 0 to 15
        ax.set_ylim(-y_shift, X_MAX - y_shift)       # y: 0 to 15, same range, so the box is square
        ax.set_aspect("equal", adjustable="box")
        ax.grid(alpha=0.25)

        self.canvas.draw_idle()

        # equation: LaTeX string -> FormulaView
        f_l, F_l = spec["f_latex"], spec["F_latex"]
        at_b = F_l.replace("@", f"{b:g}")
        at_a = F_l.replace("@", f"{a:g}")
        if at_a.startswith("-"):
            at_a = f"({at_a})"

        dec = f"{exact:.4f}".rstrip("0").rstrip(".")
        if spec["rational"]:
            fa = Fraction(self.start_slider.value(), SCALE)
            fb = Fraction(self.stop_slider.value(), SCALE)
            frac = F(fb) - F(fa)
            if frac.denominator == 1:
                tail = f"= {frac.numerator}"
            else:
                sign = "-" if frac < 0 else ""
                tail = rf"= {sign}\frac{{{abs(frac.numerator)}}}{{{frac.denominator}}} = {dec}"
        else:
            tail = rf"\approx {dec}"

        F_x = F_l.replace("@", "x")
        self.formula.set_latex(
            rf"\int_{{{a:g}}}^{{{b:g}}} {f_l}\,dx"
            rf" = \left[{F_x}\right]_{{{a:g}}}^{{{b:g}}}"
            rf" = {at_b} - {at_a} {tail}"
        )

        note = "<br>Red area below the axis counts as negative." if (yf < 0).any() else ""
        self.equation.setText(
            f"<span style='font-size:15px'>Shaded area under {name} "
            f"from x = {a:g} to x = {b:g}</span>{note}"
        )

        self.readout.setText(f"Area: {exact:.4f}")


if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    w = AreaPlot()
    w.resize(900, 700)
    w.show()
    sys.exit(app.exec())