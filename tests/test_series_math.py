"""Taylor coefficients and polynomials in app/widgets/series_math.py."""
import math

import numpy as np
import pytest

from app.widgets import series_math as sm


def test_maclaurin_coefficients_match_the_standard_series():
    assert sm.coefficients("e^x", 0, 4) == pytest.approx([1, 1, 1 / 2, 1 / 6, 1 / 24])
    assert sm.coefficients("sin(x)", 0, 5) == pytest.approx([0, 1, 0, -1 / 6, 0, 1 / 120], abs=1e-12)
    assert sm.coefficients("cos(x)", 0, 4) == pytest.approx([1, 0, -1 / 2, 0, 1 / 24], abs=1e-12)
    assert sm.coefficients("1/(1-x)", 0, 4) == pytest.approx([1, 1, 1, 1, 1])
    assert sm.coefficients("ln(1+x)", 0, 4) == pytest.approx([0, 1, -1 / 2, 1 / 3, -1 / 4])
    assert sm.coefficients("arctan(x)", 0, 7) == pytest.approx([0, 1, 0, -1 / 3, 0, 1 / 5, 0, -1 / 7], abs=1e-12)


@pytest.mark.parametrize("name,a", [("e^x", 1.0), ("sin(x)", 0.7), ("cos(x)", -2.0),
                                    ("1/(1-x)", -0.5), ("ln(1+x)", 1.0), ("arctan(x)", 1.5)])
def test_polynomials_close_in_on_the_function_near_the_center(name, a):
    f = sm.FUNCTIONS[name][0]
    x = a + 0.3 * min(1.0, sm.radius(name, a))
    errors = [abs(sm.taylor_poly(name, a, n, x) - f(x)) for n in (1, 4, 10)]
    assert errors[0] > errors[1] > errors[2] and errors[2] < 1e-4


def test_degree_zero_is_the_value_at_the_center():
    assert sm.taylor_poly("cos(x)", 0.5, 0, 3.0) == pytest.approx(math.cos(0.5))


def test_radius_and_centers():
    assert sm.radius("e^x") == math.inf
    assert sm.radius("1/(1-x)", -1) == 2 and sm.radius("ln(1+x)", 1) == 2
    assert sm.radius("arctan(x)", 0) == 1
    assert sm.center_ok("ln(1+x)", 0) and not sm.center_ok("ln(1+x)", -1)
    assert not sm.center_ok("1/(1-x)", 1)


def test_partial_sums_blow_up_outside_the_radius():
    inside = [sm.taylor_poly("1/(1-x)", 0, n, 0.5) for n in (5, 20)]
    outside = [sm.taylor_poly("1/(1-x)", 0, n, 1.5) for n in (5, 20)]
    assert abs(inside[1] - 2) < abs(inside[0] - 2)
    assert abs(outside[1]) > 10 * abs(outside[0])


def test_works_on_arrays():
    xs = np.linspace(-0.5, 0.5, 5)
    assert sm.taylor_poly("e^x", 0, 12, xs) == pytest.approx(np.exp(xs))
