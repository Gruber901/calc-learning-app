"""Unit circle widget: a circle (left) and a sin/cos/tan graph (right), both driven
by ONE value: the angle in whole degrees (the slider's value)."""
import math
import tempfile
from fractions import Fraction
from pathlib import Path

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer, Signal
from PySide6.QtGui import (QColor, QFont, QFontMetricsF, QPainter, QPalette, QPen,
                           QPixmap, QPolygonF)
from PySide6.QtWidgets import (QButtonGroup, QCheckBox, QComboBox, QHBoxLayout, QLabel,
                               QPushButton, QRadioButton, QSlider, QVBoxLayout, QWidget)

# Import matplotlib AFTER PySide6 so it picks PySide6 as its Qt binding.
from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
from matplotlib.figure import Figure

COS_COLOR = "#2f6fed"   # blue  = cos = x
SIN_COLOR = "#e0453a"   # red   = sin = y
TAN_COLOR = "#2e9d57"   # green = tan

# ---------------------------------------------------------------- math helpers
# First-quadrant "reference" values: ref angle -> (sin, cos) as exact text.
_SIN_COS = {0: ("0", "1"), 30: ("1/2", "√3/2"), 45: ("√2/2", "√2/2"),
            60: ("√3/2", "1/2"), 90: ("1", "0")}
_TAN = {0: "0", 30: "√3/3", 45: "1", 60: "√3"}
SNAP_ANGLES = sorted(set(range(0, 361, 30)) | set(range(0, 361, 45)))

CURVE_CHOICES = {"Sin": ("sin",), "Cos": ("cos",), "Sin & Cos": ("sin", "cos"),
                 "Tan": ("tan",), "All three": ("sin", "cos", "tan")}


def _signed(text, sign):
    return text if text == "0" or sign > 0 else "-" + text


def exact_values(deg):
    """(cos, sin, tan) as exact text for special angles, else None.
    Uses the reference angle (distance to the x-axis) + the quadrant's signs."""
    d = deg % 360
    if d <= 90:
        ref, s_sign, c_sign = d, 1, 1
    elif d <= 180:
        ref, s_sign, c_sign = 180 - d, 1, -1
    elif d <= 270:
        ref, s_sign, c_sign = d - 180, -1, -1
    else:
        ref, s_sign, c_sign = 360 - d, -1, 1
    if ref not in _SIN_COS:
        return None
    sin_t, cos_t = _SIN_COS[ref]
    tan_t = "undefined" if ref == 90 else _signed(_TAN[ref], s_sign * c_sign)
    return _signed(cos_t, c_sign), _signed(sin_t, s_sign), tan_t


def radian_label(deg):
    """Degrees -> fraction of pi, e.g. 60 -> 'π/3', 120 -> '2π/3'."""
    f = Fraction(deg, 180)
    if f == 0:
        return "0"
    n, d = f.numerator, f.denominator
    top = "π" if n == 1 else f"{n}π"
    return top if d == 1 else f"{top}/{d}"


# ---------------------------------------------------------------- circle canvas
class CircleCanvas(QWidget):
    angleDragged = Signal(int)   # whole degrees, 0-359

    def __init__(self):
        super().__init__()
        self.deg = 0
        self.show_quadrants = False
        self.show_labels = True
        self.use_degrees = False
        self.setMinimumSize(560, 500)

    def set_angle(self, deg):
        self.deg = deg
        self.update()

    def set_show_quadrants(self, on):
        self.show_quadrants = on
        self.update()

    def set_show_labels(self, on):
        self.show_labels = on
        self.update()

    def set_degrees(self, on):
        self.use_degrees = on
        self.update()

    def _tone(self, alpha):
        """Theme-aware color: the current text color at a given opacity (works on dark or light)."""
        col = QColor(self.palette().color(QPalette.ColorRole.WindowText))
        col.setAlpha(alpha)
        return col

    def _geometry(self):
        """Center and radius, recomputed from the widget size so it always fits.
        The labels reach ~1.85R sideways and ~1.7R up/down, so R is the smaller of
        width/3.8 and height/3.5 (width and height checked separately, not just the short side)."""
        center = QPointF(self.width() / 2, self.height() / 2)
        return center, min(self.width() / 3.8, self.height() / 3.5)

    def point_pos(self):
        """Where the point on the circle sits, in this widget's pixels."""
        c, R = self._geometry()
        t = math.radians(self.deg)
        return QPointF(c.x() + R * math.cos(t), c.y() - R * math.sin(t))  # y is flipped

    # -- dragging the point
    def mousePressEvent(self, e):
        self._drag(e.position())

    def mouseMoveEvent(self, e):
        if e.buttons() & Qt.MouseButton.LeftButton:
            self._drag(e.position())

    def _drag(self, pos):
        c, _ = self._geometry()
        deg = round(math.degrees(math.atan2(c.y() - pos.y(), pos.x() - c.x()))) % 360
        self.angleDragged.emit(deg)

    # -- drawing
    def paintEvent(self, _):
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        c, R = self._geometry()
        pt = self.point_pos()
        ext = R * 1.55
        font = QFont()
        font.setPointSizeF(max(8.0, R / 12.5))   # text scales with the circle
        p.setFont(font)
        fm = QFontMetricsF(font)

        if self.show_quadrants:
            self._paint_quadrants(p, c, R, ext)

        # spokes at every special angle (textbook-style reference diagram)
        if self.show_labels:
            p.setPen(QPen(self._tone(60), 1))
            for a in SNAP_ANGLES[:-1]:                # [:-1] drops 360, same spot as 0
                t = math.radians(a)
                p.drawLine(c, QPointF(c.x() + R * math.cos(t), c.y() - R * math.sin(t)))

        # axes with arrowheads at both ends, plus x / y names
        p.setPen(QPen(self._tone(170), 1.5))
        for dx, dy in ((1, 0), (-1, 0), (0, 1), (0, -1)):
            self._arrow(p, c, QPointF(c.x() + dx * ext, c.y() - dy * ext))
        p.setPen(self._tone(220))
        self._text(p, fm, QPointF(c.x() + ext + 6, c.y() + 14), "x", "left")
        self._text(p, fm, QPointF(c.x() - 12, c.y() - ext - 4), "y", "left")

        # the circle itself
        p.setPen(QPen(self._tone(210), 2))
        p.setBrush(Qt.BrushStyle.NoBrush)
        p.drawEllipse(c, R, R)

        if self.show_labels:
            self._paint_labels(p, fm, c, R)

        # dashed projections from the point to each axis
        p.setPen(QPen(self._tone(120), 1, Qt.PenStyle.DashLine))
        p.drawLine(pt, QPointF(pt.x(), c.y()))
        p.drawLine(pt, QPointF(c.x(), pt.y()))

        # thick colored segments ON the axes: cos along x, sin along y
        p.setPen(QPen(QColor(COS_COLOR), 6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(c, QPointF(pt.x(), c.y()))
        p.setPen(QPen(QColor(SIN_COLOR), 6, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        p.drawLine(c, QPointF(c.x(), pt.y()))

        # labels on the opposite side of each axis from the point so they don't overlap
        if abs(pt.x() - c.x()) > 24:
            y = c.y() + 18 if pt.y() <= c.y() else c.y() - 8
            p.setPen(QColor(COS_COLOR))
            p.drawText(QPointF((c.x() + pt.x()) / 2 - 10, y), "cos")
        if abs(pt.y() - c.y()) > 24:
            x = c.x() - 32 if pt.x() >= c.x() else c.x() + 8
            p.setPen(QColor(SIN_COLOR))
            p.drawText(QPointF(x, (c.y() + pt.y()) / 2 + 5), "sin")

        # angle arc + θ label
        r = R * 0.22
        p.setPen(QPen(self._tone(200), 2))
        p.drawArc(QRectF(c.x() - r, c.y() - r, 2 * r, 2 * r), 0, int(self.deg * 16))  # 1/16 deg units
        if self.deg > 12:
            mid = math.radians(self.deg) / 2
            p.drawText(QPointF(c.x() + (r + 14) * math.cos(mid) - 4,
                               c.y() - (r + 14) * math.sin(mid) + 5), "θ")

        # radius + point (drawn last so they sit on top)
        p.setPen(QPen(self._tone(255), 3))
        p.drawLine(c, pt)
        p.setPen(Qt.PenStyle.NoPen)
        p.setBrush(self._tone(255))
        p.drawEllipse(pt, 8, 8)

    # -- small drawing helpers
    def _arrow(self, p, start, end):
        """Line from start to end with a small arrowhead at end."""
        p.drawLine(start, end)
        ang = math.atan2(end.y() - start.y(), end.x() - start.x())
        for side in (1, -1):
            a = ang + math.pi + side * 0.45           # fold back 0.45 rad on each side
            p.drawLine(end, QPointF(end.x() + 10 * math.cos(a), end.y() + 10 * math.sin(a)))

    def _text(self, p, fm, pos, text, align):
        """Draw text anchored at pos: align 'left' starts there, 'right' ends there, else centered."""
        w = fm.horizontalAdvance(text)
        x = pos.x() if align == "left" else pos.x() - w if align == "right" else pos.x() - w / 2
        p.drawText(QPointF(x, pos.y() + fm.height() / 4), text)   # +h/4 centers vertically

    def _paint_labels(self, p, fm, c, R):
        for a in SNAP_ANGLES[:-1]:
            t = math.radians(a)
            ct, st = math.cos(t), math.sin(t)
            on_circle = QPointF(c.x() + R * ct, c.y() - R * st)

            p.setPen(Qt.PenStyle.NoPen)               # a dot where each spoke meets the circle
            p.setBrush(self._tone(220))
            p.drawEllipse(on_circle, 4, 4)

            # everything is outside the circle: the angle (in the unit the switch is on)
            # sits closest to the rim, the (cos, sin) coordinates sit beyond it
            txt = f"{a}°" if self.use_degrees else radian_label(a)
            cos_t, sin_t, _ = exact_values(a)
            coord = f"({cos_t}, {sin_t})"
            ang_pen, coord_pen = self._tone(200), self._tone(235)
            gap = 0.12 * R                              # about half a text row

            if abs(ct) < 0.1:       # top / bottom: angle left of the y-axis, coordinates right of it
                y = c.y() - 1.14 * R * (1 if st > 0 else -1)
                p.setPen(ang_pen)
                self._text(p, fm, QPointF(c.x() - 8, y), txt, "right")
                p.setPen(coord_pen)
                self._text(p, fm, QPointF(c.x() + 8, y), coord, "left")
            elif abs(st) < 0.1:     # left / right: angle below the x-axis, coordinates above it
                x = c.x() + 1.1 * R * (1 if ct > 0 else -1)
                align = "left" if ct > 0 else "right"
                p.setPen(ang_pen)
                self._text(p, fm, QPointF(x, c.y() + gap), txt, align)
                p.setPen(coord_pen)
                self._text(p, fm, QPointF(x, c.y() - gap), coord, align)
            else:                   # everywhere else: angle just outside the rim, coordinates beyond
                p.setPen(ang_pen)
                self._text(p, fm, QPointF(c.x() + 1.13 * R * ct, c.y() - 1.13 * R * st),
                           txt, "center")
                p.setPen(coord_pen)
                self._text(p, fm, QPointF(c.x() + 1.40 * R * ct, c.y() - 1.40 * R * st),
                           coord, "left" if ct > 0 else "right")

    def _paint_quadrants(self, p, c, R, ext):
        # (x direction, y direction, color, label) -- the "All Students Take Calculus" rule
        quads = [(1, -1, "#2e9d57", "I\nall +"), (-1, -1, "#e0453a", "II\nsin +"),
                 (-1, 1, "#2f6fed", "III\ntan +"), (1, 1, "#e0a030", "IV\ncos +")]
        for sx, sy, color, label in quads:
            x0, x1 = sorted((c.x(), c.x() + sx * ext))
            y0, y1 = sorted((c.y(), c.y() + sy * ext))
            fill = QColor(color)
            fill.setAlpha(28)
            p.fillRect(QRectF(x0, y0, x1 - x0, y1 - y0), fill)
            p.setPen(QColor(color))
            box = QRectF(c.x() + sx * R * 1.35 - 35, c.y() + sy * R * 1.45 - 20, 70, 40)
            p.drawText(box, Qt.AlignmentFlag.AlignCenter, label)


# ---------------------------------------------------------------- wave graph
class WavePlot(FigureCanvasQTAgg):
    def __init__(self):
        fig = Figure(layout="constrained")
        super().__init__(fig)
        self.ax = fig.add_subplot(111)
        self._deg = 0
        self.shown = ("sin", "cos")

        x = np.linspace(0, 2 * np.pi, 1441)
        with np.errstate(all="ignore"):
            tan = np.tan(x)
        tan[np.abs(tan) > 6] = np.nan          # NaN breaks the line at each asymptote
        self.curves = {}                        # key -> (line, dot)
        for key, y, color, label in [("sin", np.sin(x), SIN_COLOR, "sin θ"),
                                     ("cos", np.cos(x), COS_COLOR, "cos θ"),
                                     ("tan", tan, TAN_COLOR, "tan θ")]:
            (line,) = self.ax.plot(x, y, color=color, lw=2, label=label)
            (dot,) = self.ax.plot([], [], "o", color=color, ms=8)
            self.curves[key] = (line, dot)
        self.ax.axhline(0, color="#888", lw=1)
        self.vline = self.ax.axvline(0, color="#999", ls="--", lw=1)
        self.ax.set_xlim(0, 2 * np.pi)
        self.ax.grid(alpha=0.3)
        self.set_units(False)
        self.set_shown(self.shown)

    def set_units(self, degrees):
        self.ax.set_xticks(np.arange(5) * np.pi / 2)
        self.ax.set_xticklabels(["0°", "90°", "180°", "270°", "360°"] if degrees
                                else ["0", "π/2", "π", "3π/2", "2π"])
        self.draw()

    def set_shown(self, keys):
        self.shown = keys
        for key, (line, _) in self.curves.items():
            line.set_visible(key in keys)
        self.ax.set_ylim((-3, 3) if "tan" in keys else (-1.3, 1.3))
        self.ax.legend(handles=[self.curves[k][0] for k in keys], loc="upper right")
        self.set_cursor(self._deg)

    def set_cursor(self, deg):
        """Move the dashed vertical line and the dots to the current angle."""
        self._deg = deg
        t = math.radians(deg)
        c = math.cos(t)
        values = {"sin": math.sin(t), "cos": c,
                  "tan": None if abs(c) < 1e-9 else math.sin(t) / c}
        lo, hi = self.ax.get_ylim()
        self.vline.set_xdata([t, t])
        for key, (_, dot) in self.curves.items():
            v = values[key]
            ok = key in self.shown and v is not None and lo <= v <= hi
            dot.set_visible(ok)
            if ok:
                dot.set_data([t], [v])
        self.draw()


# ---------------------------------------------------------------- check / radio styling
ACCENT = "#3d7bd9"


def _check_icon():
    """Draw a white checkmark once, save it as a PNG, and return its path for the stylesheet.
    (Stylesheets can't draw a checkmark themselves; they can only load an image.)"""
    path = Path(tempfile.gettempdir()) / "unit_circle_check.png"
    if not path.exists():
        pix = QPixmap(16, 16)
        pix.fill(Qt.GlobalColor.transparent)
        p = QPainter(pix)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setPen(QPen(QColor("white"), 2.4, Qt.PenStyle.SolidLine,
                      Qt.PenCapStyle.RoundCap, Qt.PenJoinStyle.RoundJoin))
        p.drawPolyline(QPolygonF([QPointF(3.5, 8.5), QPointF(6.8, 11.8), QPointF(12.5, 4.8)]))
        p.end()
        pix.save(str(path))
    return path.as_posix()      # forward slashes: Qt stylesheets need them, even on Windows


def _indicator_css():
    """Widget-level stylesheet. It beats the app-wide one for the same properties, so these
    boxes look right even if styles.py restyles QCheckBox / QRadioButton."""
    return f"""
    QCheckBox, QRadioButton {{ spacing: 6px; }}
    QCheckBox::indicator, QRadioButton::indicator {{
        width: 14px; height: 14px; border: 2px solid #8a93a6;
        background: transparent; image: none;
    }}
    QCheckBox::indicator {{ border-radius: 4px; }}
    QRadioButton::indicator {{ border-radius: 9px; }}
    QCheckBox::indicator:hover, QRadioButton::indicator:hover {{ border-color: {ACCENT}; }}
    QCheckBox::indicator:checked {{
        background: {ACCENT}; border-color: {ACCENT}; image: url({_check_icon()});
    }}
    QRadioButton::indicator:checked {{
        border-color: {ACCENT};
        background: qradialgradient(cx:0.5, cy:0.5, radius:0.5, fx:0.5, fy:0.5,
                                    stop:0 {ACCENT}, stop:0.5 {ACCENT},
                                    stop:0.6 transparent, stop:1 transparent);
    }}
    """


# ---------------------------------------------------------------- the full widget
class UnitCircleWidget(QWidget):
    def __init__(self):
        super().__init__()
        self.circle = CircleCanvas()
        self.plot = WavePlot()

        self.angle_label = QLabel()
        self.angle_label.setStyleSheet("font-size: 20px; font-weight: bold;")
        self.readout = QLabel()
        self.readout.setTextFormat(Qt.TextFormat.RichText)
        self.readout.setWordWrap(True)
        self.readout.setStyleSheet("font-size: 16px;")

        self.slider = QSlider(Qt.Orientation.Horizontal)
        self.slider.setRange(0, 360)

        self.rad_btn = QRadioButton("Radians")     # radio buttons: pick exactly one unit
        self.deg_btn = QRadioButton("Degrees")
        group = QButtonGroup(self)
        group.addButton(self.rad_btn)
        group.addButton(self.deg_btn)
        self.rad_btn.setChecked(True)
        self.snap_box = QCheckBox("Snap")          # check boxes: independent on/off options
        self.snap_box.setChecked(True)
        self.labels_btn = QCheckBox("Labels")
        self.labels_btn.setChecked(True)
        self.quad_btn = QCheckBox("Quadrants")
        self.play_btn = QPushButton("▶ Play")
        self.play_btn.setCheckable(True)

        self.curve_box = QComboBox()
        self.curve_box.addItems(list(CURVE_CHOICES))
        self.curve_box.setCurrentText("Sin & Cos")

        controls = QHBoxLayout()
        for w in (self.rad_btn, self.deg_btn, self.snap_box, self.labels_btn,
                  self.quad_btn, self.play_btn):
            controls.addWidget(w)
        left = QVBoxLayout()
        readings = QHBoxLayout()                 # θ and the three values share one row
        readings.addWidget(self.angle_label)
        readings.addSpacing(16)
        readings.addWidget(self.readout, 1)
        left.addWidget(self.circle, 1)
        left.addLayout(readings)
        left.addWidget(self.slider)
        left.addLayout(controls)

        picker = QHBoxLayout()
        picker.addWidget(QLabel("Show:"))
        picker.addWidget(self.curve_box)
        picker.addStretch(1)
        right = QVBoxLayout()
        right.addWidget(self.plot, 1)
        right.addLayout(picker)

        root = QHBoxLayout(self)
        root.addLayout(left, 3)                  # circle side gets the larger share (3 : 2)
        root.addLayout(right, 2)

        self._timer = QTimer(self)
        self._timer.setInterval(16)

        self.slider.valueChanged.connect(self._on_slider)
        self.circle.angleDragged.connect(self.slider.setValue)
        self.rad_btn.toggled.connect(self._on_units)
        self.quad_btn.toggled.connect(self.circle.set_show_quadrants)
        self.labels_btn.toggled.connect(self.circle.set_show_labels)
        self.play_btn.toggled.connect(self._on_play)
        self._timer.timeout.connect(lambda: self.slider.setValue((self.slider.value() + 1) % 361))
        self.curve_box.currentTextChanged.connect(
            lambda text: self.plot.set_shown(CURVE_CHOICES[text]))

        self.setStyleSheet(_indicator_css())   # own look for check/radio boxes (see helper)
        self.slider.setValue(45)

    def _on_slider(self, val):
        if self.snap_box.isChecked() and not self._timer.isActive():
            snapped = min(SNAP_ANGLES, key=lambda a: abs(a - val))
            if snapped != val:
                self.slider.blockSignals(True)       # avoid re-entering this function
                self.slider.setValue(snapped)
                self.slider.blockSignals(False)
        self._refresh()

    def _on_units(self):
        self.circle.set_degrees(self.deg_btn.isChecked())
        self.plot.set_units(self.deg_btn.isChecked())
        self._refresh()

    def _on_play(self, on):
        self.play_btn.setText("⏸ Pause" if on else "▶ Play")
        self._timer.start() if on else self._timer.stop()

    def _refresh(self):
        deg = self.slider.value()
        self.circle.set_angle(deg)
        self.plot.set_cursor(deg)
        self.angle_label.setText(f"θ = {deg}°" if self.deg_btn.isChecked()
                                 else f"θ = {radian_label(deg)}")
        self.readout.setText(self._readout_html(deg))

    def _readout_html(self, deg):
        t = math.radians(deg)
        c = math.cos(t)
        values = [c, math.sin(t), None if abs(c) < 1e-9 else math.sin(t) / c]
        exact = exact_values(deg)
        rows = []
        for i, (name, color) in enumerate([("cos", COS_COLOR), ("sin", SIN_COLOR), ("tan", TAN_COLOR)]):
            v = values[i]
            if v is None:
                text = "undefined"
            else:
                v = 0.0 if abs(v) < 1e-12 else v
                ex = exact[i] if exact else None
                text = (f"{v:.3f}" if ex is None else ex if ex in ("0", "1", "-1")
                        else f"{ex} ≈ {v:.3f}")
            rows.append(f'<span style="color:{color}"><b>{name} θ</b> = {text}</span>')
        return "&nbsp;&nbsp;&nbsp;&nbsp;".join(rows)     # one row (wraps if the window is narrow)


if __name__ == "__main__":      # run this file directly to test the widget on its own
    import sys
    from PySide6.QtWidgets import QApplication
    app = QApplication(sys.argv)
    w = UnitCircleWidget()
    w.resize(1200, 640)
    w.show()
    sys.exit(app.exec())