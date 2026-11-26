import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QLabel, QSlider,
                               QVBoxLayout, QWidget)

# name -> (f, f'). Derivatives are written by hand so "true" slope is exact.
FUNCTIONS = {
    "sin(x)": (np.sin, np.cos),
    "x²":     (lambda x: x**2,  lambda x: 2 * x),
    "x³":     (lambda x: x**3,  lambda x: 3 * x**2),
    "x":      (lambda x: x,     lambda x: 1.0 + 0 * x),
}

SCALE = 1000          # slider ints -> floats (1000 = 1.000)
X_MIN, X_MAX = -3, 3


class DerivativeDefinitionWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.xs = np.linspace(X_MIN, X_MAX, 600)

        # --- plot (artists are created once, then only updated) ---
        self.canvas = FigureCanvas(Figure(figsize=(6, 4)))
        self.ax = self.canvas.figure.add_subplot(111)
        self.ax.grid(True, alpha=0.3)
        (self.curve,)   = self.ax.plot([], [], "b-", lw=2, label="f(x)")
        (self.secant,)  = self.ax.plot([], [], "r-", label="secant")
        (self.tangent,) = self.ax.plot([], [], "g--", label="tangent (true f'(x))")
        (self.points,)  = self.ax.plot([], [], "ko")
        self.ax.legend(loc="upper left")

        # --- controls ---
        self.combo = QComboBox()
        self.combo.addItems(FUNCTIONS.keys())
        self.s_left  = self._make_slider(-1000)   # x
        self.s_right = self._make_slider(1500)    # x + h
        self.readout = QLabel()

        layout = QVBoxLayout(self)
        layout.addWidget(self.combo)
        layout.addWidget(self.canvas, stretch=1)
        layout.addLayout(self._row("left x", self.s_left))
        layout.addLayout(self._row("right x", self.s_right))
        layout.addWidget(self.readout)

        self.combo.currentTextChanged.connect(self.set_function)
        self.set_function(self.combo.currentText())

    def _make_slider(self, start):
        s = QSlider(Qt.Horizontal)
        s.setRange(X_MIN * SCALE, X_MAX * SCALE)
        s.setValue(start)
        s.valueChanged.connect(self.redraw)
        return s

    def _row(self, text, slider):
        row = QHBoxLayout()
        row.addWidget(QLabel(text))
        row.addWidget(slider)
        return row

    def set_function(self, name):
        f, _ = FUNCTIONS[name]
        y = f(self.xs)
        self.curve.set_data(self.xs, y)
        pad = 0.1 * (y.max() - y.min() or 1)
        self.ax.set_xlim(X_MIN, X_MAX)
        self.ax.set_ylim(y.min() - pad, y.max() + pad)
        self.redraw()

    def redraw(self):
        f, df = FUNCTIONS[self.combo.currentText()]
        x1 = self.s_left.value() / SCALE
        x2 = self.s_right.value() / SCALE
        y1, y2 = f(x1), f(x2)
        h = x2 - x1
        true_slope = float(df(x1))

        self.tangent.set_data(self.xs, y1 + true_slope * (self.xs - x1))
        self.points.set_data([x1, x2], [y1, y2])

        if abs(h) < 1e-9:                      # avoid dividing by 0
            self.secant.set_data([], [])
            self.readout.setText(f"h = 0 → secant slope undefined    f'(x) = {true_slope:.4f}")
        else:
            m = float((y2 - y1) / h)           # [f(x+h) - f(x)] / h
            self.secant.set_data(self.xs, y1 + m * (self.xs - x1))
            self.readout.setText(
                f"h = {h:.3f}    secant slope = {m:.4f}    "
                f"f'(x) = {true_slope:.4f}    error = {abs(m - true_slope):.4f}")
        self.canvas.draw_idle()