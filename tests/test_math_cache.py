"""The math image cache: keys are stable and each look gets its own file."""
from app.widgets import math_cache as mc


def test_default_key_matches_explicit_lesson_settings():
    # Lesson images cached before stroke/dpi became parameters must keep their file names.
    assert mc.cache_key("x^2", 18, "#1a1a1a") == mc.cache_key("x^2", 18, "#1a1a1a",
                                                               mc.MATH_STROKE, mc.DPI)


def test_card_look_gets_a_different_file():
    assert mc.cache_key("x^2", 18, "#000") != mc.cache_key("x^2", 18, "#000", stroke=0, dpi=220)


def test_math_pattern_finds_inline_pieces():
    assert [m.group(1) for m in mc.MATH_PATTERN.finditer("a $x$ and $y^2$")] == ["x", "y^2"]
