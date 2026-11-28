"""Volume of revolution widget: disk / washer method about the x-axis.

Left  = 2D plot of the curve(s) with the current slice as a vertical segment.
Right = 3D solid with the same slice drawn as a disk / washer.
"""
import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QLabel, QSlider, QVBoxLayout,
                               QWidget)

from app.widgets.formula_view import FormulaView
from app.widgets.revolution3d import N_THETA, Revolution3D

# --- DATA START ---
# One entry per dropdown choice. A disk is a washer with r = None (radius 0).
# The widget only reads this table, so adding an option never touches drawing code.
OPTIONS = [
    {"label": "y = x",  "R": lambda x: x, "r": None,
     "a": 0, "b": 2, "a_tex": "0", "b_tex": "2",
     "integrand": r"(x)^2", "exact_tex": r"\dfrac{8\pi}{3}", "exact_val": 8 * np.pi / 3},
    {"label": "y = x²", "R": lambda x: x ** 2, "r": None,
     "a": 0, "b": 2, "a_tex": "0", "b_tex": "2",
     "integrand": r"(x^2)^2", "exact_tex": r"\dfrac{32\pi}{5}", "exact_val": 32 * np.pi / 5},
    {"label": "y = √x", "R": lambda x: np.sqrt(x), "r": None,
     "a": 0, "b": 4, "a_tex": "0", "b_tex": "4",
     "integrand": r"(\sqrt{x})^2", "exact_tex": r"8\pi", "exact_val": 8 * np.pi},
    {"label": "y = sin x", "R": lambda x: np.sin(x), "r": None,
     "a": 0, "b": np.pi, "a_tex": "0", "b_tex": r"\pi",
     "integrand": r"(\sin x)^2", "exact_tex": r"\dfrac{\pi^2}{2}", "exact_val": np.pi ** 2 / 2},
    {"label": "Washer: y = x and y = x²", "R": lambda x: x, "r": lambda x: x ** 2,
     "a": 0, "b": 1, "a_tex": "0", "b_tex": "1",
     "integrand": r"\left[(x)^2 - (x^2)^2\right]", "exact_tex": r"\dfrac{2\pi}{15}", "exact_val": 2 * np.pi / 15},
    {"label": "Washer: y = √x and y = x²", "R": lambda x: np.sqrt(x), "r": lambda x: x ** 2,
     "a": 0, "b": 1, "a_tex": "0", "b_tex": "1",
     "integrand": r"\left[(\sqrt{x})^2 - (x^2)^2\right]", "exact_tex": r"\dfrac{3\pi}{10}", "exact_val": 3 * np.pi / 10},
]
# --- DATA END ---

N_X = 40       # points along the axis of revolution (fewer = smoother rotation)
SLIDER_MAX = 100


class VolumeRevolution(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        # --- controls
        self.picker = QComboBox()
        self.picker.addItems([o["label"] for o in OPTIONS])
        self.slider = QSlider(Qt.Horizontal)
        self.slider.setRange(0, SLIDER_MAX)
        self.slider.setValue(SLIDER_MAX // 2)

        # --- canvases (2D left, 3D right)
        self.fig2d = Figure(tight_layout=True)
        self.canvas2d = FigureCanvasQTAgg(self.fig2d)
        self.fig3d = Figure(tight_layout=True)
        self.canvas3d = FigureCanvasQTAgg(self.fig3d)
        self.r3d = Revolution3D(self.fig3d, self.canvas3d)   # rotation, zoom, view buttons

        # --- labels
        self.equation = FormulaView()          # rendered math, same card as Area Plot
        self.slice_info = QLabel()
        self.slice_info.setAlignment(Qt.AlignCenter)

        # --- layout
        top = QHBoxLayout()
        top.addWidget(QLabel("Region:"))
        top.addWidget(self.picker, 1)

        plots = QHBoxLayout()
        plots.addWidget(self.canvas2d, 1)
        plots.addWidget(self.canvas3d, 1)

        bottom = QHBoxLayout()
        bottom.addWidget(QLabel("Slice position:"))
        bottom.addWidget(self.slider, 1)

        root = QVBoxLayout(self)
        root.addLayout(top)
        root.addLayout(plots, 1)
        root.addLayout(self.r3d.view_bar())     # one click instead of fiddly dragging
        root.addLayout(bottom)
        root.addWidget(self.equation)
        root.addWidget(self.slice_info)

        # --- state for the artists that move with the slider
        self._slice2d = None
        self._slice3d = None
        self._opt = OPTIONS[0]

        # --- signals: dropdown = full redraw, slider = highlight only
        self.picker.currentIndexChanged.connect(self._on_option_changed)
        self.slider.valueChanged.connect(self._update_slice)

        self._on_option_changed(0)

    # ---------- helpers
    def _t(self):
        """Slider value -> x position of the slice."""
        o = self._opt
        return o["a"] + (o["b"] - o["a"]) * self.slider.value() / SLIDER_MAX

    @staticmethod
    def _radii(o, x):
        """Outer and inner radius at x (inner is 0 for a disk)."""
        R = o["R"](np.asarray(x, dtype=float))
        r = o["r"](np.asarray(x, dtype=float)) if o["r"] else np.zeros_like(R)
        return R, r

    # ---------- full redraw (dropdown changed)
    def _on_option_changed(self, index):
        self._opt = o = OPTIONS[index]
        self.slider.blockSignals(True)
        self.slider.setValue(SLIDER_MAX // 2)
        self.slider.blockSignals(False)

        x = np.linspace(o["a"], o["b"], N_X)
        R, r = self._radii(o, x)
        m = float(R.max()) * 1.1

        # 2D
        self.fig2d.clear()
        ax = self.fig2d.add_subplot(111)
        ax.fill_between(x, r, R, color="#4c8bf5", alpha=0.25)
        ax.plot(x, R, color="#4c8bf5", lw=2)
        if o["r"]:
            ax.plot(x, r, color="#e8833a", lw=2)
        ax.axhline(0, color="black", lw=1)
        ax.set_xlim(o["a"] - 0.05 * (o["b"] - o["a"]), o["b"] * 1.05)
        ax.set_ylim(-0.05 * m, m)
        ax.set_xlabel("x (axis of revolution)")
        self.ax2d = ax

        # 3D (surface drawn once here, not on every slider tick)
        self.ax3d = self.r3d.new_axes(o["a"], o["b"], m)
        self.r3d.surface(x, R, "#4c8bf5")
        if o["r"]:                                  # washer: inner surface too
            self.r3d.surface(x, r, "#e8833a")

        # equation line (depends on option only)
        self.equation.set_latex(
            rf"V = \pi \int_{{{o['a_tex']}}}^{{{o['b_tex']}}} {o['integrand']}\,dx"
            rf" = {o['exact_tex']}")

        self._slice2d = None
        self._slice3d = None
        self._update_slice()

    # ---------- cheap redraw (slider moved)
    def _update_slice(self, *_):
        o = self._opt
        t = self._t()
        R, r = self._radii(o, t)
        R, r = float(R), float(r)

        for artist in (self._slice2d, self._slice3d):
            if artist is not None:
                artist.remove()

        (self._slice2d,) = self.ax2d.plot([t, t], [r, R], color="#d62728", lw=3)

        rad = np.linspace(r, R, 2)
        theta = np.linspace(0, 2 * np.pi, N_THETA)
        RAD, TH = np.meshgrid(rad, theta)
        self._slice3d = self.ax3d.plot_surface(
            np.full_like(RAD, t), RAD * np.cos(TH), RAD * np.sin(TH),
            color="#d62728", alpha=0.9, linewidth=0, shade=False, zorder=10)

        area = np.pi * (R ** 2 - r ** 2)
        if o["r"]:
            self.slice_info.setText(
                f"x = {t:.2f}:  A = π(R² − r²) = π({R:.2f}² − {r:.2f}²) = {area:.2f}")
        else:
            self.slice_info.setText(
                f"x = {t:.2f}:  A = πR² = π({R:.2f})² = {area:.2f}")

        self.canvas2d.draw_idle()
        self.canvas3d.draw_idle()