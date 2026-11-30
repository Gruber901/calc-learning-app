from PySide6.QtCore import Qt, Property, QPropertyAnimation, QEasingCurve, QRectF, QPointF, QSize, Signal
from PySide6.QtGui import QPainter, QTransform, QColor, QFont, QPen, QTextOption, QPixmap
from PySide6.QtWidgets import QWidget, QSizePolicy
from app.styles import PALETTE
from app.widgets.math_render import render_latex, DPI

# Card text sizes (pt). Math images still shrink to fit the card.
MATH_PT = 46        # math on the front and back
FRONT_PT = 32       # plain-text front
ANSWER_PT = 34      # plain-text answer
NOTE_PT = 21        # the note under the answer


class FlipCard(QWidget):
    flipped = Signal(bool)  # emitted when the animation ends; True = back showing
    turned = Signal(bool)   # emitted as soon as a flip starts; True = heading to the back
    FRONT_BG = QColor(PALETTE["card"])
    BACK_BG = QColor(PALETTE["card"])


    def __init__(self, parent=None):
        super().__init__(parent)
        self._angle = 0.0            # 0 = front, 180 = back
        self._front = ""
        self._formula = ""
        self._explanation = ""
        self._showing_back = False   # logical target state
        self._latex = ""
        self._name_latex = ""
        self._front_pix = None
        self._pix = None

        self._anim = QPropertyAnimation(self, b"angle", self)
        self._anim.setDuration(400)
        self._anim.setEasingCurve(QEasingCurve.InOutCubic)
        self._anim.finished.connect(lambda: self.flipped.emit(self._showing_back))

        self.setMinimumSize(420, 280)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setCursor(Qt.PointingHandCursor)

    # --- the animated property -------------------------------------------
    def _get_angle(self):
        return self._angle

    def _set_angle(self, value):
        self._angle = value
        self.update()                # schedule a repaint every time it changes


    def _make_pix(self, latex, size_pt, max_w, max_h):
        img = render_latex(latex, size_pt) if latex else None
        if not img:
            return None
        scale = min(96 / DPI, max_w / img.width(), max_h / img.height())
        dpr = self.devicePixelRatioF()
        size = QSize(max(1, int(img.width() * scale * dpr)), max(1, int(img.height() * scale * dpr)))
        pix = QPixmap.fromImage(img.scaled(size, Qt.KeepAspectRatio, Qt.SmoothTransformation))
        pix.setDevicePixelRatio(dpr)
        return pix

    def _has_note(self):
        return bool(self._explanation.strip())

    def _rebuild_pixmap(self):
        tw, full_h = self.width() - 88, self.height() - 88
        self._front_pix = self._make_pix(self._name_latex, MATH_PT, tw, full_h)  # whole card
        back_h = full_h / 2 if self._has_note() else full_h      # top half, or all of it
        self._pix = self._make_pix(self._latex, MATH_PT, tw, back_h)

    def resizeEvent(self, e):
        self._rebuild_pixmap()
        super().resizeEvent(e)

    angle = Property(float, _get_angle, _set_angle)

    # --- public API (what flashcards.py will call) ------------------------
    def set_card(self, front, formula, explanation, latex="", name_latex ="", show_back=False):
        """Load a new card, snapped to the front (or the back) with no animation."""
        self._anim.stop()
        self._front, self._formula, self._explanation = front, formula, explanation
        self._latex = latex
        self._name_latex = name_latex
        self._showing_back = show_back
        self._angle = 180.0 if show_back else 0.0
        self._rebuild_pixmap()
        self.update()

    def showing_back(self):
        return self._showing_back

    def flip(self):
        self._showing_back = not self._showing_back
        self._anim.stop()
        self._anim.setStartValue(self._angle)   # start from where we are, so
        self._anim.setEndValue(180.0 if self._showing_back else 0.0)  # spam-clicks reverse smoothly
        self._anim.start()
        self.turned.emit(self._showing_back)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            self.flip()

    # --- drawing ---------------------------------------------------------
    def paintEvent(self, _):
        
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        p.setRenderHint(QPainter.TextAntialiasing)
        p.setRenderHint(QPainter.SmoothPixmapTransform)

        back = self._angle > 90

        t = QTransform()
        t.translate(self.width() / 2, self.height() / 2)  # 3. move to widget center
        t.rotate(self._angle, Qt.YAxis)                   # 2. spin around the Y axis
        if back:
            t.scale(-1, 1)                                # 1. undo the mirroring
        p.setTransform(t)

        w, h = self.width() - 40, self.height() - 40
        rect = QRectF(-w / 2, -h / 2, w, h)               # centered on (0, 0)

        p.setPen(QPen(QColor(PALETTE["card_border"]), 2))
        p.setBrush(self.BACK_BG if back else self.FRONT_BG)
        p.drawRoundedRect(rect, 18, 18)

        inner = rect.adjusted(24, 24, -24, -24)
        p.setPen(QColor(PALETTE["card_ink"]))

        if not back:
            if self._front_pix:
                sz = self._front_pix.deviceIndependentSize()
                p.drawPixmap(QPointF(inner.center().x() - sz.width() / 2,
                                    inner.center().y() - sz.height() / 2), self._front_pix)
            else:
                self._text(p, inner, self._front, FRONT_PT, bold=True)
        else:
            if self._has_note():                          # answer on top, note below
                half = inner.height() / 2
                top = QRectF(inner.left(), inner.top(), inner.width(), half)
                bottom = QRectF(inner.left(), inner.top() + half, inner.width(), half)
            else:                                         # no note: answer in the middle
                top, bottom = inner, None

            if self._pix:
                sz = self._pix.deviceIndependentSize()
                p.drawPixmap(QPointF(top.center().x() - sz.width() / 2,
                                        top.center().y() - sz.height() / 2), self._pix)
            else:
                self._text(p, top, self._formula, ANSWER_PT, bold=True)     # fallback

            if bottom is not None:
                self._text(p, bottom, self._explanation, NOTE_PT)

    def _text(self, p, rect, text, size, bold=False):
        f = QFont(self.font())
        f.setPointSize(size)
        f.setBold(bold)
        p.setFont(f)
        opt = QTextOption(Qt.AlignCenter)
        opt.setWrapMode(QTextOption.WordWrap)
        p.drawText(rect, text, opt)


if __name__ == "__main__":      # quick test: python -m app.widgets.flip_card
    import sys
    from PySide6.QtWidgets import QApplication
    app = QApplication(sys.argv)
    card = FlipCard()
    card.set_card("Product Rule",
                  "d/dx [f(x)g(x)] = f'(x)g(x) + f(x)g'(x)",
                  "Use this when differentiating two functions multiplied together.")
    card.resize(600, 400)
    card.show()
    sys.exit(app.exec())