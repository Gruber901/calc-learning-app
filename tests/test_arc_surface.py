"""The math behind the Arc Length, Surface Area and f / f′ / F graphs (no Qt needed)."""
import numpy as np
import pytest

from app.widgets.arc_length import CURVES, arc_length, polyline_length
from app.widgets.f_fprime_F import accumulation
from app.widgets.functions import FUNCTIONS
from app.widgets.surface_area import OPTIONS, frustum_areas, surface_area


def line(x):
    return np.asarray(x, dtype=float)


def test_arc_length_of_y_equals_x_is_root_2():
    assert arc_length(lambda x: np.ones_like(x), 0, 1) == pytest.approx(np.sqrt(2))
    assert polyline_length(line, 0, 1, 1) == pytest.approx(np.sqrt(2))   # a line is its own chord


def test_known_arc_lengths():
    # y = x^(3/2) on [0, 4]: (8/27)(10^(3/2) - 1);  y = cosh x on [-1, 1]: 2 sinh 1
    assert arc_length(lambda x: 1.5 * np.sqrt(x), 0, 4) == pytest.approx(8 / 27 * (10 ** 1.5 - 1))
    assert arc_length(np.sinh, -1, 1) == pytest.approx(2 * np.sinh(1))


@pytest.mark.parametrize("curve", CURVES, ids=lambda c: c["label"])
def test_polyline_converges_to_arc_length(curve):
    a, b = curve["a"], curve["b"]
    exact = arc_length(curve["d1"], a, b)
    errors = [exact - polyline_length(curve["f"], a, b, n) for n in (1, 4, 16, 64, 256)]
    assert all(e >= -1e-12 for e in errors)              # chords never beat the curve
    assert all(e2 <= e1 + 1e-12 for e1, e2 in zip(errors, errors[1:]))
    assert errors[-1] < 1e-4


def test_cone_surface_matches_pi_r_slant():
    # y = (r/h) x on [0, h] turns into a cone with radius r and slant √(r² + h²)
    r, h = 3.0, 4.0
    f = lambda x: r / h * np.asarray(x, dtype=float)
    d1 = lambda x: np.full_like(x, r / h)
    expected = np.pi * r * np.hypot(r, h)                # π r ℓ = 15π
    assert surface_area(f, d1, 0, h) == pytest.approx(expected)
    assert frustum_areas(f, 0, h, 7).sum() == pytest.approx(expected)   # exact for any n


@pytest.mark.parametrize("opt", OPTIONS, ids=lambda o: o["label"])
def test_surface_options_exact_values(opt):
    """Each dropdown's closed-form answer matches the integral, and the bands converge."""
    numeric = surface_area(opt["f"], opt["d1"], opt["a"], opt["b"])
    assert numeric == pytest.approx(opt["exact_val"], rel=1e-5)
    bands = frustum_areas(opt["f"], opt["a"], opt["b"], 2000).sum()
    assert bands == pytest.approx(opt["exact_val"], rel=1e-3)


@pytest.mark.parametrize("name", list(FUNCTIONS))
def test_accumulation_starts_at_zero_and_has_slope_f(name):
    spec = FUNCTIONS[name]
    assert float(accumulation(spec, 0.0)) == pytest.approx(0.0)
    x, h = 2.0, 1e-5
    slope = (accumulation(spec, x + h) - accumulation(spec, x - h)) / (2 * h)
    assert slope == pytest.approx(float(spec["f"](np.float64(x))), rel=1e-6)
