"""Surface area of revolution about the x-axis.

Left  = 2D profile: the curve, cut into n bands, each band's slant edge drawn as a chord.
Right = 3D surface with the highlighted band drawn as a frustum (a cone with its tip cut off).

A band from x₀ to x₁ turns into a frustum of area 2π · r̄ · Δs (average radius times
slant length). Adding up every band and letting n grow gives
S = 2π ∫ f(x) √(1 + f′(x)²) dx.

The math (frustum_areas, surface_area) is plain numpy with no Qt, so it can be tested.
"""
import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QApplication, QComboBox, QHBoxLayout, QLabel, QSlider,
                               QVBoxLayout, QWidget)

from app.widgets.arc_length import integrate
from app.widgets.formula_view import FormulaView
from app.widgets.revolution3d import Revolution3D

# --- DATA START ---
# f, d1 = curve and derivative on [a, b]; integrand = f(x)√(1 + f′(x)²) as it prints;
# exact_tex / exact_val = the closed-form answer (checked against the numeric one in tests).
OPTIONS = [
    {"label": "Cone: y = x/2", "f": lambda x: x / 2, "d1": lambda x: np.full_like(x, 0.5),
     "a": 0, "b": 2, "a_tex": "0", "b_tex": "2",
     "integrand": r"\dfrac{x}{2}\sqrt{1 + \left(\dfrac{1}{2}\right)^2}",
     "exact_tex": r"\sqrt{5}\,\pi", "exact_val": np.sqrt(5) * np.pi},
    {"label": "y = √x", "f": np.sqrt, "d1": lambda x: 0.5 / np.sqrt(x),
     "a": 0, "b": 4, "a_tex": "0", "b_tex": "4",
     "integrand": r"\sqrt{x}\,\sqrt{1 + \left(\dfrac{1}{2\sqrt{x}}\right)^2}",
     "exact_tex": r"\dfrac{\pi}{6}(17\sqrt{17} - 1)",
     "exact_val": np.pi / 6 * (17 * np.sqrt(17) - 1)},
    {"label": "y = x³", "f": lambda x: x ** 3, "d1": lambda x: 3 * x ** 2,
     "a": 0, "b": 1, "a_tex": "0", "b_tex": "1",
     "integrand": r"x^3\sqrt{1 + (3x^2)^2}",
     "exact_tex": r"\dfrac{\pi}{27}(10\sqrt{10} - 1)",
     "exact_val": np.pi / 27 * (10 * np.sqrt(10) - 1)},
    {"label": "y = sin x", "f": np.sin, "d1": np.cos,
     "a": 0, "b": np.pi, "a_tex": "0", "b_tex": r"\pi",
     "integrand": r"\sin x\,\sqrt{1 + (\cos x)^2}",
     "exact_tex": r"2\pi\left(\sqrt{2} + \ln(1 + \sqrt{2})\right)",
     "exact_val": 2 * np.pi * (np.sqrt(2) + np.log(1 + np.sqrt(2)))},
    {"label": "Sphere: y = √(4 − x²)", "f": lambda x: np.sqrt(np.maximum(4 - x ** 2, 0)),
     "d1": lambda x: -x / np.sqrt(4 - x ** 2),
     "a": -2, "b": 2, "a_tex": "-2", "b_tex": "2",
     "integrand": r"\sqrt{4 - x^2}\,\sqrt{1 + \left(\dfrac{-x}{\sqrt{4 - x^2}}\right)^2}",
     "exact_tex": r"16\pi", "exact_val": 16 * np.pi},
]
# --- DATA END ---

N_X = 40           # points along the axis for the smooth surface
N_MAX = 40         # most bands
SURFACE, BAND = "#4c8bf5", "#d62728"


# ---------------------------------------------------------------- math (no Qt)
def frustum_areas(f, a, b, n):
    """Lateral area of each of the n frustums made by turning the chords of y = f(x)
    about the x-axis: 2π · (average radius) · (slant length)."""
    xs = np.linspace(a, b, n + 1)
    r = np.abs(f(xs))
    slant = np.hypot(np.diff(xs), np.diff(r))
    return 2 * np.pi * (r[:-1] + r[1:]) / 2 * slant


def surface_area(f, d1, a, b):
    """S = 2π ∫ₐᵇ |f(x)| √(1 + f′(x)²) dx."""
    return 2 * np.pi * integrate(lambda x: np.abs(f(x)) * np.sqrt(1 + d1(x) ** 2), a, b)


# ---------------------------------------------------------------- widget
class SurfaceArea(QWidget):
    def __init__(self, parent=None):
        super().__init__(parent)

        # --- controls
        self.picker = QComboBox()
        self.picker.addItems([o["label"] for o in OPTIONS])
        self.n_slider = QSlider(Qt.Horizontal)
        self.n_slider.setRange(1, N_MAX)
        self.n_slider.setValue(6)
        self.band_slider = QSlider(Qt.Horizontal)
        self.band_slider.setRange(1, 6)
        self.band_slider.setValue(3)
        self.n_label, self.band_label = QLabel(), QLabel()

        # --- canvases (2D left, 3D right)
        self.fig2d = Figure(tight_layout=True)
        self.canvas2d = FigureCanvasQTAgg(self.fig2d)
        self.fig3d = Figure(tight_layout=True)
        self.canvas3d = FigureCanvasQTAgg(self.fig3d)
        self.canvas = self.canvas3d                # the gallery thumbnail grabs this
        self.r3d = Revolution3D(self.fig3d, self.canvas3d)

        self.equation = FormulaView()
        self.band_info = QLabel()
        self.band_info.setAlignment(Qt.AlignCenter)
        self.band_info.setTextFormat(Qt.RichText)

        # --- layout
        top = QHBoxLayout()
        top.addWidget(QLabel("Curve:"))
        top.addWidget(self.picker, 1)

        plots = QHBoxLayout()
        plots.addWidget(self.canvas2d, 1)
        plots.addWidget(self.canvas3d, 1)

        sliders = QHBoxLayout()
        sliders.addWidget(QLabel("Bands (n):"))
        sliders.addWidget(self.n_slider, 1)
        sliders.addWidget(self.n_label)
        sliders.addSpacing(24)
        sliders.addWidget(QLabel("Highlighted band:"))
        sliders.addWidget(self.band_slider, 1)
        sliders.addWidget(self.band_label)

        root = QVBoxLayout(self)
        root.addLayout(top)
        root.addLayout(plots, 1)
        root.addLayout(self.r3d.view_bar())
        root.addLayout(sliders)
        root.addWidget(self.equation)
        root.addWidget(self.band_info)

        # --- signals: dropdown = full redraw, sliders = bands only
        self._artists2d, self._band3d = [], None
        self.picker.currentIndexChanged.connect(self._on_option_changed)
        self.n_slider.valueChanged.connect(self._on_n_changed)
        self.band_slider.valueChanged.connect(self._update_bands)

        self._on_n_changed()          # sets the band slider's range
        self._on_option_changed(0)

    # ---------- full redraw (curve changed)
    def _on_option_changed(self, index):
        self._opt = o = OPTIONS[index]
        x = np.linspace(o["a"], o["b"], N_X)
        R = np.abs(o["f"](x))
        m = float(R.max()) * 1.1

        # 2D profile, with its mirror image below the axis to hint at the turning
        self.fig2d.clear()
        ax = self.fig2d.add_subplot(111)
        xf = np.linspace(o["a"], o["b"], 300)
        yf = o["f"](xf)
        ax.plot(xf, yf, color=SURFACE, lw=2)
        ax.plot(xf, -yf, color=SURFACE, lw=1, ls="--", alpha=0.5)
        ax.axhline(0, color="black", lw=1)
        ax.set_xlim(o["a"] - 0.05 * (o["b"] - o["a"]), o["b"] + 0.05 * (o["b"] - o["a"]))
        ax.set_ylim(-m, m)
        ax.set_aspect("equal", adjustable="box")
        ax.set_xlabel("x (axis of revolution)")
        ax.grid(alpha=0.25)
        self.ax2d = ax

        # 3D (smooth surface drawn once here, not on every slider tick)
        self.ax3d = self.r3d.new_axes(o["a"], o["b"], m)
        self.r3d.surface(x, R, SURFACE, alpha=0.25)

        self.equation.set_latex(
            rf"S = 2\pi \int_{{{o['a_tex']}}}^{{{o['b_tex']}}} {o['integrand']}\,dx"
            rf" = {o['exact_tex']} \approx {o['exact_val']:.4f}")

        self._artists2d, self._band3d = [], None
        self._update_bands()

    # ---------- band sliders
    def _on_n_changed(self, *_):
        n = self.n_slider.value()
        keep = min(self.band_slider.value(), n)
        self.band_slider.blockSignals(True)
        self.band_slider.setRange(1, n)
        self.band_slider.setValue(max(1, keep))
        self.band_slider.blockSignals(False)
        if hasattr(self, "_opt"):
            self._update_bands()

    def _update_bands(self, *_):
        o = self._opt
        n, k = self.n_slider.value(), self.band_slider.value()
        self.n_label.setText(str(n))
        self.band_label.setText(f"{k} of {n}")

        for artist in self._artists2d + [self._band3d]:
            if artist is not None:
                artist.remove()

        xs = np.linspace(o["a"], o["b"], n + 1)
        rs = np.abs(o["f"](xs))
        x0, x1, r0, r1 = xs[k - 1], xs[k], rs[k - 1], rs[k]

        ax = self.ax2d
        self._artists2d = [
            ax.plot(xs, rs, color=BAND, lw=1, alpha=0.45, marker="o", ms=3)[0],   # all chords
            ax.plot([x0, x1], [r0, r1], color=BAND, lw=4, solid_capstyle="round")[0],
            ax.plot([x0, x1], [-r0, -r1], color=BAND, lw=2, alpha=0.5)[0],
            ax.axvspan(x0, x1, color=BAND, alpha=0.08),
        ]
        self._band3d = self.r3d.surface(np.array([x0, x1]), np.array([r0, r1]), BAND,
                                        alpha=0.9, zorder=10, shade=False)

        areas = frustum_areas(o["f"], o["a"], o["b"], n)
        rbar, ds = (r0 + r1) / 2, float(np.hypot(x1 - x0, r1 - r0))
        self.band_info.setText(
            f"Band {k}: x from {x0:.2f} to {x1:.2f}.&nbsp;&nbsp;&nbsp;Area = 2π · r̄ · Δs = "
            f"2π({rbar:.3f})({ds:.3f}) = {areas[k - 1]:.4f}<br>"
            f"All {n} band{'s' if n > 1 else ''} together: {areas.sum():.4f}"
            "&nbsp;&nbsp;&nbsp;&nbsp;&nbsp;"
            f"exact surface area: {o['exact_val']:.4f}")

        self.canvas2d.draw_idle()
        self.canvas3d.draw_idle()


if __name__ == "__main__":
    import sys
    app = QApplication(sys.argv)
    w = SurfaceArea()
    w.resize(1100, 800)
    w.show()
    sys.exit(app.exec())
