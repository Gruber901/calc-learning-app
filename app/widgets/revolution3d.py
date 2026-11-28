"""Shared 3D setup for the solids of revolution (Volume of Revolution, Surface Area).

Revolution3D owns one matplotlib 3D axes on a canvas and gives it the behavior both
graphs want: turntable rotation, a tilt that stops at straight up / down, mouse-wheel
zoom, and one-click view buttons. x is always the axis of revolution.
"""
import matplotlib
import numpy as np
from matplotlib.ticker import MaxNLocator
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton

# Dragging rotates like a turntable: left-right spins around, up-down tilts, and the
# solid never rolls sideways. matplotlib 3.10+ defaults to "arcball", which rolls
# freely and made the solid jump around. Older versions already behave like "azel".
if "axes3d.mouserotationstyle" in matplotlib.rcParams:
    matplotlib.rcParams["axes3d.mouserotationstyle"] = "azel"

# (elevation, azimuth) in degrees.
VIEWS = {
    "Default": (20, -60),
    "Side": (0, -90),      # x runs left-right: shows the profile
    "End-on": (0, 0),      # looking down the x axis: shows the disk/ring
}
N_THETA = 36               # points around the axis


class Revolution3D:
    def __init__(self, fig, canvas):
        self.fig, self.canvas = fig, canvas
        self.ax = None
        self._clamp_cid = None
        self._base_aspect, self._zoom_level = (1, 1, 1), 1.0
        canvas.mpl_connect("scroll_event", self._zoom)

    def new_axes(self, a, b, m):
        """Fresh 3D axes for x in [a, b] and radius up to m. Returns the axes."""
        self.fig.clear()
        ax = self.fig.add_subplot(111, projection="3d")
        ax.computed_zorder = False   # draw in zorder order so highlights are never hidden
        ax.view_init(elev=VIEWS["Default"][0], azim=VIEWS["Default"][1], roll=0)
        ax.set_xlim(a, b)
        ax.set_ylim(-m, m)
        ax.set_zlim(-m, m)
        self._base_aspect = (b - a, 2 * m, 2 * m)
        self._zoom_level = 1.0
        ax.set_box_aspect(self._base_aspect, zoom=1.0)
        ax.set_xlabel("x")
        ax.xaxis.set_major_locator(MaxNLocator(3))   # the x axis is short: avoid crowded ticks
        self.ax = ax

        # Connected after the new axes so it runs after matplotlib's own drag handler.
        if self._clamp_cid is not None:
            self.canvas.mpl_disconnect(self._clamp_cid)
        self._clamp_cid = self.canvas.mpl_connect("motion_notify_event", self._clamp_tilt)
        return ax

    def surface(self, x, radius, color, alpha=0.3, zorder=1, shade=True):
        """Surface swept by y = radius(x) turning about the x axis."""
        theta = np.linspace(0, 2 * np.pi, N_THETA)
        X, TH = np.meshgrid(x, theta)
        RAD = np.tile(radius, (N_THETA, 1))
        return self.ax.plot_surface(X, RAD * np.cos(TH), RAD * np.sin(TH),
                                    color=color, alpha=alpha, linewidth=0, shade=shade,
                                    rcount=N_THETA, ccount=len(x), zorder=zorder)

    def view_bar(self):
        """A row of view buttons for under the 3D plot."""
        row = QHBoxLayout()
        row.addStretch(1)
        row.addWidget(QLabel("3D view:"))
        for name in VIEWS:
            btn = QPushButton(name)
            btn.clicked.connect(lambda _=False, n=name: self.set_view(n))
            row.addWidget(btn)
        row.addWidget(QLabel("(drag to rotate, scroll to zoom)"))
        return row

    def set_view(self, name):
        elev, azim = VIEWS[name]
        self.ax.view_init(elev=elev, azim=azim, roll=0)
        self.canvas.draw_idle()

    def _clamp_tilt(self, event):
        """Stop the tilt at straight down / straight up, so the solid never flips over."""
        ax = self.ax
        if event.inaxes is ax and abs(ax.elev) > 90:
            ax.view_init(elev=max(-90, min(90, ax.elev)), azim=ax.azim, roll=0)

    def _zoom(self, event):
        """Mouse wheel zooms the 3D box in and out."""
        if self.ax is None or event.inaxes is not self.ax:
            return
        # matplotlib normalizes the aspect, so zoom must go through `zoom=`
        factor = 1.1 if event.button == "up" else 0.9
        self._zoom_level = min(2.0, max(0.5, self._zoom_level * factor))
        self.ax.set_box_aspect(self._base_aspect, zoom=self._zoom_level)
        self.canvas.draw_idle()
