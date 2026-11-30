"""Math behind the series graphs (Plan K), plus a smoke test that each widget builds."""
import math

import numpy as np

import pytest
from PySide6.QtWidgets import QApplication

from app.widgets import sequence_plot as sp


# ---------------------------------------------------------------- sequence plot
def test_band_index_for_one_over_n():
    # |1/n| >= 0.1 exactly for n <= 10, so every term after the 10th is inside the band
    assert sp.band_index(lambda n: 1 / n, 0.0, 0.1) == 10
    assert sp.band_index(lambda n: 1 / n, 0.0, 0.01) == 100


def test_band_index_is_zero_when_every_term_is_inside():
    assert sp.band_index(lambda n: 1 / n, 0.0, 2) == 0


def test_band_index_grows_as_epsilon_shrinks():
    seq = next(s for s in sp.SEQUENCES if s["L"] == math.e)
    ns = [sp.band_index(seq["a"], seq["L"], eps) for eps in (0.1, 0.01, 0.001)]
    assert ns[0] < ns[1] < ns[2] and ns[2] is not None


def test_no_band_index_without_a_limit():
    assert sp.band_index(lambda n: (-1.0) ** n, 1.0, 0.5) is None


def test_every_listed_limit_is_right():
    for s in sp.SEQUENCES:
        if s["L"] is not None:
            assert sp.band_index(s["a"], s["L"], sp.EPSILONS[-1]) is not None, s["label"]


# ---------------------------------------------------------------- widgets
@pytest.fixture(scope="module")
def qapp():
    return QApplication.instance() or QApplication([])


def test_sequence_plot_builds_and_redraws(qapp):
    w = sp.SequencePlot()
    for i in range(w.seq_box.count()):
        w.seq_box.setCurrentIndex(i)
        for e in (0, len(sp.EPSILONS) - 1):
            w.eps_slider.setValue(e)
    assert w.readout.text()


# ---------------------------------------------------------------- partial sums
from app.widgets import partial_sums as ps


def test_partial_sums_of_known_series():
    assert ps.partial_sums("telescoping", 9)[-1] == pytest.approx(1 - 1 / 10)
    assert ps.partial_sums("geometric", 3, 0.5).tolist() == pytest.approx([1, 1.5, 1.75])
    assert ps.partial_sums("harmonic", 4)[-1] == pytest.approx(1 + 1 / 2 + 1 / 3 + 1 / 4)


def test_series_sums():
    assert ps.series_sum("geometric", 0.5) == pytest.approx(2)
    assert ps.series_sum("geometric", -0.5) == pytest.approx(2 / 3)
    assert ps.series_sum("geometric", 1.0) is None and ps.series_sum("geometric", -1.0) is None
    assert ps.series_sum("p", 2.0) == pytest.approx(math.pi ** 2 / 6, abs=1e-9)
    assert ps.series_sum("p", 4.0) == pytest.approx(math.pi ** 4 / 90, abs=1e-9)
    assert ps.series_sum("p", 1.0) is None and ps.series_sum("harmonic") is None
    assert ps.series_sum("alternating") == pytest.approx(math.log(2))


def test_partial_sums_head_toward_the_sum():
    for key, p in (("p", 1.5), ("alternating", None), ("geometric", -0.8)):
        total = ps.series_sum(key, p)
        s = ps.partial_sums(key, 400, p)
        assert abs(s[-1] - total) < abs(s[9] - total)


def test_partial_sums_widget_builds(qapp):
    w = ps.PartialSums()
    for i in range(w.series_box.count()):
        w.series_box.setCurrentIndex(i)
        w.n_slider.setValue(ps.N_MAX)
        if w.param_box.isVisibleTo(w):
            for v in (0, w.param_slider.maximum()):
                w.param_slider.setValue(v)
        assert w.readout.text()


# ---------------------------------------------------------------- integral test
from app.widgets import integral_test as it


def test_exact_integrals():
    assert it.integral("p", 1, 2, 2.0) == pytest.approx(0.5)
    assert it.integral("p", 1, math.e, 1.0) == pytest.approx(1)
    assert it.improper_integral("p", 1, 2.0) == pytest.approx(1)
    assert it.improper_integral("p", 1, 1.0) is None and it.improper_integral("p", 1, 0.5) is None
    assert it.improper_integral("arctan", 1) == pytest.approx(math.pi / 4)
    assert it.improper_integral("xlnx", 2) is None
    assert it.improper_integral("gauss", 1) == pytest.approx(0.5 / math.e)


@pytest.mark.parametrize("key,p", [("p", 0.5), ("p", 1.0), ("p", 2.0), ("arctan", None),
                                   ("xlnx", None), ("gauss", None)])
def test_partial_sum_is_trapped_between_the_integrals(key, p):
    for last in (3, 10, 40):
        lower, s, upper = it.bounds(key, last, p)
        assert lower <= s <= upper


def test_convergent_sums_respect_the_cap():
    for key, p in (("p", 2.0), ("arctan", None), ("gauss", None)):
        total = it.series_sum(key, p)
        start = it.FUNCTIONS[key]["start"]
        assert it.improper_integral(key, start, p) <= total <= float(it.f(key, start, p)) + it.improper_integral(key, start, p)
    assert it.series_sum("arctan") == pytest.approx(sum(1 / (1 + n * n) for n in range(1, 200000)), abs=1e-5)


def test_integral_test_widget_builds(qapp):
    w = it.IntegralTest()
    for i in range(w.f_box.count()):
        w.f_box.setCurrentIndex(i)
        for v in (3, it.N_MAX):
            w.n_slider.setValue(v)
        assert w.readout.text()
    w.f_box.setCurrentIndex(0)
    for v in (0, w.p_slider.maximum()):
        w.p_slider.setValue(v)


# ---------------------------------------------------------------- gallery cards
from app.widgets.graph_card import fit_rect


def test_fit_rect_never_crops_and_centers():
    assert fit_rect(880, 440, 440, 220) == (0, 0, 440, 220)          # same shape: fills the slot
    assert fit_rect(1000, 1000, 440, 220) == (110, 0, 220, 220)      # square: bars left and right
    assert fit_rect(2000, 500, 440, 220) == (0, 55, 440, 110)        # very wide: bars above and below


# ---------------------------------------------------------------- taylor builder
from app.widgets import taylor_builder as tb


def test_good_interval_grows_with_degree():
    xs = np.linspace(-4, 4, 1601)
    small = tb.good_interval("e^x", 0, 2, 0.01, xs)
    big = tb.good_interval("e^x", 0, 10, 0.001, xs)
    assert small[0] <= 0 <= small[1] and small[1] - small[0] < 1
    assert big[0] <= -2 and big[1] >= 2 and big[1] < 3


def test_good_interval_stops_at_the_radius():
    xs = np.linspace(-0.99, 4, 2000)
    lo, hi = tb.good_interval("ln(1+x)", 0, 15, 0.01, xs)
    assert hi <= 1.05                                   # R = 1: no degree reaches past x = 1


def test_poly_tex():
    assert tb.poly_tex("e^x", 0, 2) == r"P_{2}(x) = 1 + x + 0.5\,x^{2}"
    assert tb.poly_tex("sin(x)", 0, 7).endswith(r"+ \ldots") is False   # only 4 nonzero terms
    assert "(x - 1)" in tb.poly_tex("e^x", 1, 1)
    assert tb.poly_tex("sin(x)", 0, 0) == "P_{0}(x) = 0"


def test_taylor_builder_widget_builds(qapp):
    w = tb.TaylorBuilder()
    for i in range(w.f_box.count()):
        w.f_box.setCurrentIndex(i)
        for n in (0, tb.N_MAX):
            w.n_slider.setValue(n)
        for a in (0, w.a_slider.maximum()):
            w.a_slider.setValue(a)
        w._set_center(0.0)
        assert w.center() == 0
        assert w.readout.text()


# ---------------------------------------------------------------- radius of convergence
from app.widgets import radius_convergence as rc


def test_sums_at_match_known_values():
    assert rc.sums_at("1/(1-x)", 0.5, 3).tolist() == pytest.approx([1, 1.5, 1.75, 1.875])
    assert rc.sums_at("1/(1-x)", 0.5, 60)[-1] == pytest.approx(2)
    assert rc.sums_at("e^x", 1.0, 20)[-1] == pytest.approx(math.e)
    assert rc.sums_at("arctan(x)", 1.0, 2001)[-1] == pytest.approx(math.pi / 4, abs=1e-3)


def test_partial_sums_blow_up_outside():
    s = rc.sums_at("ln(1+x)", 1.3, 60)
    assert abs(s[-1]) > 100


def test_status_and_interval():
    assert rc.status("ln(1+x)", 1.0) == "endpoint in" and rc.status("ln(1+x)", -1.0) == "endpoint out"
    assert rc.status("1/(1-x)", -1.0) == "endpoint out" and rc.status("arctan(x)", -1.0) == "endpoint in"
    assert rc.status("1/(1-x)", 0.95) == "inside" and rc.status("1/(1-x)", 1.05) == "outside"
    assert rc.status("e^x", 3.0) == "inside"
    assert rc.interval_text("ln(1+x)") == "(-1, 1]" and rc.interval_text("e^x") == "(−∞, ∞)"


def test_radius_widget_builds(qapp):
    w = rc.RadiusConvergence()
    for i in range(w.f_box.count()):
        w.f_box.setCurrentIndex(i)
        for x in (-1.5, -1, 0, 1, 1.5):
            w.set_x(x)
            assert w.readout.text()
        w.n_slider.setValue(rc.N_MAX)
