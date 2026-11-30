"""Lesson figures: spec checks, cache keys, rendering, and display in examples and the quiz."""
from app.widgets import figures

TRI = {"kind": "right-triangle", "base": 12, "height": 5,
       "angle": "\\theta", "adj": "12", "opp": "5", "hyp": "13"}


def test_good_spec_has_no_problems():
    assert figures.problems(TRI) == []
    assert figures.problems([TRI, dict(TRI, caption="two")]) == []


def test_bad_specs_are_reported():
    assert figures.problems({"kind": "circle"})
    assert figures.problems(dict(TRI, base=0))
    assert figures.problems(dict(TRI, sides="3"))      # unknown key
    assert figures.problems([])


CIRCLE = {"kind": "unit-circle", "degrees": 150, "angle": "\\frac{5\\pi}{6}", "point": "P",
          "triangle": True, "ref": "\\frac{\\pi}{6}"}
GRAPH = {"kind": "trig-graph", "functions": ["sin", "cos"], "periods": 1}


def test_unit_circle_and_graph_specs():
    assert figures.problems(CIRCLE) == [] and figures.problems(GRAPH) == []
    assert figures.problems({"kind": "unit-circle", "astc": True}) == []
    assert figures.problems({"kind": "unit-circle", "ref": "x"})          # ref needs degrees
    assert figures.problems(dict(GRAPH, functions=["tan"]))
    assert figures.problems(dict(GRAPH, periods=0))
    assert figures.problems(dict(CIRCLE, base=3))                         # triangle key on a circle


def test_every_kind_renders(tmp_path, monkeypatch):
    monkeypatch.setenv("CALC_APP_CACHE_DIR", str(tmp_path))
    for spec in (CIRCLE, dict(CIRCLE, degrees=300), {"kind": "unit-circle", "astc": True}, GRAPH):
        assert figures.ensure_png(spec).read_bytes()[:4] == b"\x89PNG"


def test_labels_lists_every_label():
    assert sorted(figures.labels(TRI)) == sorted(["\\theta", "12", "5", "13"])


def test_cache_key_depends_on_spec():
    assert figures.cache_key(TRI) == figures.cache_key(dict(TRI))
    assert figures.cache_key(TRI) != figures.cache_key(dict(TRI, hyp="x"))


def test_renders_png(tmp_path, monkeypatch):
    monkeypatch.setenv("CALC_APP_CACHE_DIR", str(tmp_path))
    path = figures.ensure_png([TRI, dict(TRI, top_angle="60\\degree", caption="b")])
    assert path.parent == tmp_path and path.read_bytes()[:8] == b"\x89PNG\r\n\x1a\n"
    assert figures.cached([TRI, dict(TRI, top_angle="60\\degree", caption="b")])


def test_example_and_quiz_question_show_the_figure(tmp_path, monkeypatch):
    from PySide6.QtWidgets import QApplication
    from app.quiz import lesson_questions
    from app.widgets.example_block import ExampleBlock
    from app.widgets.figure_label import FigureLabel
    QApplication.instance() or QApplication([])
    monkeypatch.setenv("CALC_APP_CACHE_DIR", str(tmp_path))
    block = ExampleBlock({"problem": "p", "solution": "s", "figure": TRI})
    labels = block.findChildren(FigureLabel)
    assert len(labels) == 1 and not labels[0].pixmap().isNull()
    with_fig = [q for q in lesson_questions() if q.figure]
    assert with_fig, "some lesson question should carry a figure"


SEQ = {"kind": "sequence", "a": "n/(n+1)", "n": 15, "limit": 1}


def test_sequence_specs():
    assert figures.problems(SEQ) == []
    assert figures.problems({"kind": "sequence", "a": "(-1)^n", "n": 12}) == []
    assert figures.problems(dict(SEQ, a="n^3"))                   # not in SEQUENCES
    assert figures.problems(dict(SEQ, n=2)) and figures.problems(dict(SEQ, n=41))
    assert figures.problems(dict(SEQ, limit="1"))
    assert figures.problems({"kind": "sequence", "a": "1/n", "n": 5, "limit_label": "L"})  # label needs a limit
    assert figures.labels(dict(SEQ, limit_label="L = e")) == ["L = e"]


def test_sequence_values():
    import numpy as np
    vals = figures.SEQUENCES["sqrt(2+a)"][0](np.arange(1, 6, dtype=float))
    assert vals[0] == 1 and abs(vals[1] - 3 ** 0.5) < 1e-12 and all(np.diff(vals) > 0)


def test_sequence_renders(tmp_path, monkeypatch):
    monkeypatch.setenv("CALC_APP_CACHE_DIR", str(tmp_path))
    for name in figures.SEQUENCES:
        spec = {"kind": "sequence", "a": name, "n": 12, "limit": 0}
        assert figures.ensure_png(spec).read_bytes()[:4] == b"\x89PNG"


def test_partial_sums_specs_and_render(tmp_path, monkeypatch):
    spec = {"kind": "partial-sums", "a": "1/2^n", "n": 8, "limit": 1}
    assert figures.problems(spec) == []
    assert figures.problems(dict(spec, a="n/(n+1)x"))
    assert figures.problems(dict(spec, a="sin(n)/n"))           # a sequence, not a series
    monkeypatch.setenv("CALC_APP_CACHE_DIR", str(tmp_path))
    for name in figures.SERIES:
        assert figures.ensure_png({"kind": "partial-sums", "a": name, "n": 10}).read_bytes()[:4] == b"\x89PNG"


def test_taylor_specs_and_render(tmp_path, monkeypatch):
    spec = {"kind": "taylor", "f": "1/(1-x)", "n": [2, 5, 10], "xmin": -1.5, "xmax": 1.5,
            "ymin": -2, "ymax": 6, "interval": True}
    assert figures.problems(spec) == []
    assert figures.problems(dict(spec, f="tan(x)"))
    assert figures.problems(dict(spec, a=1))                    # 1/(1-x) isn't defined there
    assert figures.problems(dict(spec, n=[1, 2, 3, 4]))         # at most 3 degrees
    assert figures.problems(dict(spec, n=16))
    assert figures.problems(dict(spec, xmin=2))
    assert figures.problems(dict(spec, a=-1.6))                 # center outside the picture
    monkeypatch.setenv("CALC_APP_CACHE_DIR", str(tmp_path))
    for name in ("e^x", "sin(x)", "cos(x)", "ln(1+x)", "arctan(x)"):
        s = {"kind": "taylor", "f": name, "a": 0.5, "n": 3, "xmin": -0.9, "xmax": 3, "ymin": -3, "ymax": 3}
        assert figures.ensure_png(s).read_bytes()[:4] == b"\x89PNG"
