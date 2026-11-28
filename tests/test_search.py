"""Global search (app/search.py): ranking, sections, unwritten lessons, case and accents."""
from app.content import ContentStore, iter_leaves, store
from app.search import SearchHit, build_index, normalize, search


def kinds_and_targets(hits):
    return [(h.kind, h.target) for h in hits]


def test_chain_ranks_chain_rule_topic_first():
    hits = search("chain")
    assert hits[0] == SearchHit("topic", "Chain Rule", hits[0].subtitle, "d-chain")


def test_trig_sub_finds_the_lesson():
    hits = search("trig sub")
    assert hits[0].kind == "lesson" and hits[0].target == "trig-sub"


def test_heading_word_finds_its_section():
    headings = [b["text"] for b in store().lesson("by-parts")["blocks"] if b["type"] == "heading"]
    i = next(i for i, t in enumerate(headings) if "circles" in t)
    hits = search("circles")
    assert ("section", ("by-parts", i)) in kinds_and_targets(hits)
    assert hits[0].subtitle == "Integration by Parts"


def test_unwritten_lessons_are_not_returned():
    # A made-up outline leaf with no lesson file, so this holds even once every real lesson is written.
    content = ContentStore()
    content.outline[0]["children"].append({"title": "Zebra Integrals", "lesson": "zebra-integrals"})
    assert not content.lesson_exists("zebra-integrals")
    index = build_index(content)
    assert "zebra-integrals" not in {e.hit.target for e in index if e.hit.kind == "lesson"}
    assert ("lesson", "zebra-integrals") not in kinds_and_targets(search("zebra", index=index))
    for leaf in iter_leaves(content.outline):            # every written lesson is still found
        if content.lesson_exists(leaf["lesson"]):
            assert any(e.hit.target == leaf["lesson"] for e in index if e.hit.kind == "lesson")


def test_case_and_accents_are_ignored():
    assert normalize("CHÁIN Rülé") == "chain rule"
    assert search("CHÁIN")[:1] == search("chain")[:1]
    assert search("TrIg SuB")[0].target == "trig-sub"


def test_every_word_must_match():
    assert search("chain zzzz") == []
    assert search("") == [] and search("   ") == []


class _FakeContent:
    """Just enough of ContentStore for build_index."""
    def __init__(self):
        self.outline = [{"title": "Group", "children": [
            {"title": "Series", "lesson": "series"},
            {"title": "Power Series", "lesson": "power-series"},
            {"title": "Soon", "lesson": "soon"}]}]
        self.titles = {"series": "Series", "power-series": "Power Series", "soon": "Soon"}
        self.lessons = {"series": {"blocks": [{"type": "heading", "text": "Tests for $series$"}]},
                        "power-series": {"blocks": []}}
        self.topics = [{"id": "t-ratio", "name": "Ratio Test", "formula": "lim |a(n+1)/a(n)|"},
                       {"id": "t-geo", "name": "Geometric Series", "formula": "sum r^n"},
                       {"id": "t-aard", "name": "Aardvark", "formula": "a ratio in the formula"}]

    def lesson_exists(self, lesson_id):
        return lesson_id in self.lessons


class _FakeGraph:
    def __init__(self, id, title, hint="", factory=object):
        self.id, self.title, self.hint, self.factory = id, title, hint, factory


def _fake_index():
    graphs = [_FakeGraph("g-series", "Series Explorer"), _FakeGraph("g-soon", "Series Soon", factory=None)]
    return build_index(_FakeContent(), graphs)


def test_ranking_order_and_tie_breaks():
    hits = search("series", index=_fake_index())
    assert [(h.kind, h.title) for h in hits] == [
        ("lesson", "Series"),              # 0: title starts with the query (lesson first)
        ("graph", "Series Explorer"),      # 0
        ("lesson", "Power Series"),        # 1: start of a later word
        ("section", "Tests for series"),   # 1 ($ markers stripped)
        ("topic", "Geometric Series"),     # 1
    ]
    # substring of the title (2) beats subtitle only (3), even though "Aardvark" sorts first
    hits = search("atio", index=_fake_index())
    assert [h.target for h in hits] == ["t-ratio", "t-aard"]
    hits = search("lim", index=_fake_index())        # only the formula (subtitle) matches
    assert [h.target for h in hits] == ["t-ratio"]
    hits = search("t-geo", index=_fake_index())      # topic ids are searchable
    assert [h.target for h in hits] == ["t-geo"]


def test_unwritten_lessons_and_placeholder_graphs_are_hidden():
    targets = {h.hit.target for h in _fake_index()}
    assert "soon" not in targets and "g-soon" not in targets


def test_only_graphs_with_a_widget_are_indexed():
    from app.graph_registry import GRAPHS
    targets = {e.hit.target for e in build_index() if e.hit.kind == "graph"}
    assert targets == {g.id for g in GRAPHS if g.factory}
    assert "unit-circle" in targets


def test_limit():
    assert len(search("a", limit=5)) == 5
