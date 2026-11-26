"""The approximation math in the Approximating Integrals graph (no Qt needed)."""
import numpy as np
import pytest

from app.widgets.integral_approx import approximate, error_bound


def f(x):
    return x ** 2          # exact integral on [0, 3] is 9


@pytest.mark.parametrize("key, expected", [
    ("left", 5.0),         # dx = 1: 0 + 1 + 4
    ("right", 14.0),       # 1 + 4 + 9
    ("midpoint", 8.75),    # 0.25 + 2.25 + 6.25
    ("trapezoid", 9.5),    # (5 + 14) / 2
])
def test_simple_rules_n3(key, expected):
    assert approximate(key, f, 0, 3, 3)["total"] == pytest.approx(expected)


def test_simpson_is_exact_for_cubics():
    assert approximate("simpson", lambda x: x ** 3, 0, 2, 2)["total"] == pytest.approx(4.0)


def test_simpson_needs_even_n():
    with pytest.raises(ValueError):
        approximate("simpson", f, 0, 3, 3)


@pytest.mark.parametrize("key", ["left", "right", "midpoint", "trapezoid", "simpson"])
def test_error_bound_holds_for_sin(key):
    fn = {"d1": np.cos, "d2": lambda x: -np.sin(x), "d4": np.sin}
    n = 10
    approx = approximate(key, np.sin, 0, np.pi, n)["total"]
    _order, _K, bound = error_bound(key, fn, 0, np.pi, n)
    assert abs(approx - 2.0) <= bound + 1e-12
