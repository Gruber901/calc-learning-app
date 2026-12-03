"""The user's difficulty level: "calc1" or "calc2", saved in QSettings. Calc 2 includes
all of Calc 1. A "both" saved by older versions reads as "calc2".

    from app import level
    level.current()              # "calc2" (everything) until the user picks one
    level.set("calc2")           # saves it and emits level.notifier().changed("calc2")
    level.includes("calc1")      # does calc1 content belong to the current level?

Screens connect to `notifier().changed` to refilter themselves. The pure rule
(`level_includes`) and the labels live in app/content.py, so Qt-free code can use them.
"""
from PySide6.QtCore import QObject, QSettings, Signal

from app.content import LEVEL_LABELS, level_includes, normalize_level

KEY = "user/level"
CHOICES = ("calc1", "calc2")
DEFAULT = "calc2"         # before the first-run prompt is answered nothing is hidden


def _settings():
    """Replaced in tests (tests/conftest.py) so they never touch the real settings."""
    return QSettings("CalcLearningApp", "CalcLearningApp")


class _Notifier(QObject):
    changed = Signal(str)          # the new level


_notifier = None


def notifier():
    global _notifier
    if _notifier is None:
        _notifier = _Notifier()
    return _notifier


def _stored():
    return normalize_level(_settings().value(KEY, "", type=str))


def is_set():
    """False until the user has picked a level (the first-run prompt checks this)."""
    return _stored() in CHOICES


def current():
    value = _stored()
    return value if value in CHOICES else DEFAULT


def set(value):                      # noqa: A001 (module-level name, used as level.set)
    if value not in CHOICES:
        raise ValueError(f"unknown level {value!r}")
    changed = value != current() or not is_set()
    _settings().setValue(KEY, value)
    if changed:
        notifier().changed.emit(value)


def includes(content_level):
    """True if content tagged `content_level` is in the current level."""
    return level_includes(current(), content_level)


def label(value):
    """"Calc 1" or "Calc 2" (also the suffix on out-of-level content)."""
    return LEVEL_LABELS.get(value, value)
