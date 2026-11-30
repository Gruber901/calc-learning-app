# app/widgets/layout.py
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFrame, QHBoxLayout, QScrollArea, QStyle, QWidget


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


def scrolling_panel(panel, width):
    """Put a graph's control panel (dropdowns, sliders, notes) in a vertical scroll area
    `width` px wide, so a long note can still be read in a short window. Room is kept for
    the scrollbar, so nothing shifts when it appears."""
    panel.setFixedWidth(width)
    scroll = QScrollArea()
    scroll.setObjectName("graphPanel")
    scroll.setWidget(panel)
    scroll.setWidgetResizable(True)
    scroll.setFrameShape(QFrame.NoFrame)
    scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
    bar = scroll.style().pixelMetric(QStyle.PM_ScrollBarExtent)
    scroll.setFixedWidth(width + bar + 4)
    # the panel shows the screen behind it, like it did before it scrolled
    scroll.setStyleSheet("QScrollArea#graphPanel, QScrollArea#graphPanel > QWidget > QWidget"
                         " { background: transparent; }")
    return scroll
