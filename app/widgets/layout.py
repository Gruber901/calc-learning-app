# app/widgets/layout.py
from PySide6.QtWidgets import QHBoxLayout, QWidget


def centered(inner, max_width, margins=(0, 0, 0, 0)):
    """Wrap `inner` so it grows up to `max_width`, then stays centered with equal space
    on both sides. `margins` (left, top, right, bottom) is the minimum padding around it."""
    inner.setMaximumWidth(max_width)
    outer = QWidget()
    row = QHBoxLayout(outer)
    row.setContentsMargins(*margins)
    row.addStretch(1)
    row.addWidget(inner, 1000)
    row.addStretch(1)
    return outer
