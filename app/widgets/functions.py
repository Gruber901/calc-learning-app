"""widgets/functions.py: the one list of functions every widget draws."""
import numpy as np

# f, F       = function and antiderivative
# d1, d2, d4 = 1st, 2nd, 4th derivatives (error bounds in integral_approx)
# f_latex, F_latex = how they print (@ is replaced by the variable); d1_latex = f′(x)
# rational, ylim   = used by riemann_plot
FUNCTIONS = {
    "y = x": dict(
        f=lambda x: np.asarray(x, float),
        F=lambda x: x ** 2 / 2,
        d1=lambda x: np.ones_like(x), d2=lambda x: np.zeros_like(x),
        d4=lambda x: np.zeros_like(x),
        f_latex="x", d1_latex="1", F_latex=r"\frac{@^2}{2}",
        rational=True, ylim=(-0.4, 7.0)),
    "y = x²": dict(
        f=lambda x: x ** 2,
        F=lambda x: x ** 3 / 3,
        d1=lambda x: 2 * x, d2=lambda x: 2 * np.ones_like(x),
        d4=lambda x: np.zeros_like(x),
        f_latex="x^2", d1_latex="2x", F_latex=r"\frac{@^3}{3}",
        rational=True, ylim=(-2, 45)),
    "y = √x": dict(
        f=np.sqrt,
        F=lambda x: (2 / 3) * x ** 1.5,
        d1=lambda x: 0.5 * x ** -0.5,
        d2=lambda x: -0.25 * x ** -1.5,
        d4=lambda x: -(15 / 16) * x ** -3.5,
        f_latex=r"\sqrt{x}", d1_latex=r"\frac{1}{2\sqrt{x}}", F_latex=r"\frac{2}{3}\cdot @^{3/2}",
        rational=False, ylim=(-0.2, 2.8)),
    "y = sin(x)": dict(
        f=np.sin,
        F=lambda x: -np.cos(x),
        d1=np.cos, d2=lambda x: -np.sin(x), d4=np.sin,
        f_latex=r"\sin(x)", d1_latex=r"\cos(x)", F_latex=r"-\cos(@)",
        rational=False, ylim=(-1.2, 1.2)),
    "y = x·sin(x)/2 + 3": dict(
        f=lambda x: x * np.sin(x) / 2 + 3,
        F=lambda x: (np.sin(x) - x * np.cos(x)) / 2 + 3 * x,
        d1=lambda x: (np.sin(x) + x * np.cos(x)) / 2,
        d2=lambda x: np.cos(x) - x * np.sin(x) / 2,
        d4=lambda x: -2 * np.cos(x) + x * np.sin(x) / 2,
        f_latex=r"\frac{x\sin(x)}{2} + 3",
        d1_latex=r"\frac{\sin(x) + x\cos(x)}{2}",
        F_latex=r"\frac{\sin(@) - @\cos(@)}{2} + 3@",
        rational=False, ylim=(0, 5)),

}
