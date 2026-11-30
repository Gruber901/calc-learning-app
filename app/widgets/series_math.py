"""Taylor polynomials of a few standard functions. numpy only, no Qt.

Shared by the `taylor` lesson figure (app/widgets/figures.py) and the series graphs.
Each function in FUNCTIONS has exact Taylor coefficients about any center a where it is
defined, and a radius of convergence.
"""
import math

import numpy as np


def _exp(a, k):
    return math.exp(a) / math.factorial(k)


def _sin(a, k):
    return math.sin(a + k * math.pi / 2) / math.factorial(k)


def _cos(a, k):
    return math.cos(a + k * math.pi / 2) / math.factorial(k)


def _geometric(a, k):                 # 1/(1 − x): f⁽ᵏ⁾(a) = k!/(1 − a)^(k+1)
    return 1 / (1 - a) ** (k + 1)


def _ln1p(a, k):                      # ln(1 + x)
    if k == 0:
        return math.log(1 + a)
    return (-1) ** (k - 1) / (k * (1 + a) ** k)


def _arctan(a, k):
    """arctan′(x) = 1/(1 + x²) = (1/(x − i) − 1/(x + i)) / (2i), whose derivatives are
    easy, so the kth coefficient (k ≥ 1) is a real number computed with complex ones."""
    if k == 0:
        return math.atan(a)
    m = k - 1                         # coefficient of (x − a)^k comes from the (k−1)th derivative of 1/(1 + x²)
    z = ((a - 1j) ** -(m + 1) - (a + 1j) ** -(m + 1)) / 2j
    return ((-1) ** m * z / k).real


# name -> (numpy function, TeX, coefficient(a, k), radius(a), allowed centers (lo, hi) or None)
FUNCTIONS = {
    "e^x": (np.exp, "e^x", _exp, lambda a: math.inf, None),
    "sin(x)": (np.sin, "\\sin x", _sin, lambda a: math.inf, None),
    "cos(x)": (np.cos, "\\cos x", _cos, lambda a: math.inf, None),
    "1/(1-x)": (lambda x: 1 / (1 - x), "\\frac{1}{1 - x}", _geometric, lambda a: abs(1 - a), (-math.inf, 1)),
    "ln(1+x)": (lambda x: np.log(1 + x), "\\ln(1 + x)", _ln1p, lambda a: abs(1 + a), (-1, math.inf)),
    "arctan(x)": (np.arctan, "\\arctan x", _arctan, lambda a: math.hypot(1, a), None),
}


def center_ok(name, a):
    lim = FUNCTIONS[name][4]
    return lim is None or lim[0] < a < lim[1]


def coefficients(name, a, n):
    """[c₀, c₁, …, cₙ] with f(x) ≈ Σ cₖ (x − a)ᵏ."""
    coef = FUNCTIONS[name][2]
    return [coef(a, k) for k in range(n + 1)]


def taylor_poly(name, a, n, x):
    """The degree-n Taylor polynomial of `name` about a, evaluated at x (array or number)."""
    x = np.asarray(x, dtype=float)
    out = np.zeros_like(x)
    for c in reversed(coefficients(name, a, n)):       # Horner's rule
        out = out * (x - a) + c
    return out


def radius(name, a=0.0):
    return FUNCTIONS[name][3](a)
