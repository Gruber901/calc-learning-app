"""Volume of revolution widget: disk / washer method about the x-axis.

Left  = 2D plot of the curve(s) with the current slice as a vertical segment.
Right = 3D solid with the same slice drawn as a disk / washer.
"""
import matplotlib
import numpy as np
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure
from matplotlib.ticker import MaxNLocator
from PySide6.QtCore import Qt
from PySide6.QtWidgets import (QComboBox, QHBoxLayout, QLabel, QPushButton,
                               QSlider, QVBoxLayout, QWidget)

from app.widgets.formula_view import FormulaView

# Dragging rotates like a turntable: left-right spins around, up-down tilts, and the
# solid never rolls sideways. matplotlib 3.10+ defaults to "arcball", which rolls
# freely and made the solid jump around. Older versions already behave like "azel".
if "axes3d.mouserotationstyle" in matplotlib.rcParams:
    matplotlib.rcParams["axes3d.mouserotationstyle"] = "azel"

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
N_THETA = 36   # points around the axis
SLIDER_MAX = 100

# (elevation, azimuth) in degrees. x is the axis of revolution.
VIEWS = {
    "Default": (20, -60),
    "Side": (0, -90),      # x runs left-right: shows the profile
    "End-on": (0, 0),      # looking down the x axis: shows the disk/ring
}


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

        # view buttons for the 3D plot (one click instead of fiddly dragging)
        views = QHBoxLayout()
        views.addStretch(1)
        views.addWidget(QLabel("3D view:"))
        for name in VIEWS:
            btn = QPushButton(name)
            btn.clicked.connect(lambda _=False, n=name: self._set_view(n))
            views.addWidget(btn)
        views.addWidget(QLabel("(drag to rotate, scroll to zoom)"))

        root = QVBoxLayout(self)
        root.addLayout(top)
        root.addLayout(plots, 1)
        root.addLayout(views)
        root.addLayout(bottom)
        root.addWidget(self.equation)
        root.addWidget(self.slice_info)

        # --- state for the artists that move with the slider
        self._slice2d = None
        self._slice3d = None
        self._opt = OPTIONS[0]
        self._clamp_cid = None

        # --- signals: dropdown = full redraw, slider = highlight only
        self.picker.currentIndexChanged.connect(self._on_option_changed)
        self.slider.valueChanged.connect(self._update_slice)

        # the mouse wheel zooms the 3D box
        self.canvas3d.mpl_connect("scroll_event", self._zoom)

        self._on_option_changed(0)

    # ---------- 3D interaction
    def _set_view(self, name):
        elev, azim = VIEWS[name]
        self.ax3d.view_init(elev=elev, azim=azim, roll=0)
        self.canvas3d.draw_idle()

    def _clamp_tilt(self, event):
        """Stop the tilt at straight down / straight up, so the solid never flips over."""
        ax = self.ax3d
        if event.inaxes is ax and abs(ax.elev) > 90:
            ax.view_init(elev=max(-90, min(90, ax.elev)), azim=ax.azim, roll=0)

    def _zoom(self, event):
        """Mouse wheel zooms the 3D box in and out."""
        if event.inaxes is not self.ax3d:
            return
        # matplotlib normalizes the aspect, so zoom must go through `zoom=`
        factor = 1.1 if event.button == "up" else 0.9
        self._zoom_level = min(2.0, max(0.5, self._zoom_level * factor))
        self.ax3d.set_box_aspect(self._base_aspect, zoom=self._zoom_level)
        self.canvas3d.draw_idle()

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
        self.fig3d.clear()
        ax3 = self.fig3d.add_subplot(111, projection="3d")
        ax3.computed_zorder = False   # draw in zorder order so the slice is never hidden
        ax3.view_init(elev=VIEWS["Default"][0], azim=VIEWS["Default"][1], roll=0)
        theta = np.linspace(0, 2 * np.pi, N_THETA)
        X, TH = np.meshgrid(x, theta)
        for radius, color in ((R, "#4c8bf5"), (r, "#e8833a")):
            if radius is r and not o["r"]:
                continue  # disk: no inner surface
            RAD = np.tile(radius, (N_THETA, 1))
            ax3.plot_surface(X, RAD * np.cos(TH), RAD * np.sin(TH),
                             color=color, alpha=0.3, linewidth=0, shade=True,
                             rcount=N_THETA, ccount=N_X, zorder=1)
        ax3.set_xlim(o["a"], o["b"])
        ax3.set_ylim(-m, m)
        ax3.set_zlim(-m, m)
        self._base_aspect = (o["b"] - o["a"], 2 * m, 2 * m)
        self._zoom_level = 1.0
        ax3.set_box_aspect(self._base_aspect, zoom=1.0)
        ax3.set_xlabel("x")
        ax3.xaxis.set_major_locator(MaxNLocator(3))   # the x axis is short: avoid crowded ticks
        self.ax3d = ax3

        # Connected after the new axes so it runs after matplotlib's own drag handler.
        if self._clamp_cid is not None:
            self.canvas3d.mpl_disconnect(self._clamp_cid)
        self._clamp_cid = self.canvas3d.mpl_connect("motion_notify_event", self._clamp_tilt)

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