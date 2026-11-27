"""Global search: one ranked list of lessons, lesson sections, topics and graphs.

No Qt code here (the graph registry is only read for titles and hints), so it can be
tested on its own. The nav-bar box (`app/widgets/search_bar.py`) calls `search()`.

Ranking, best first:
  0  the title is the query or starts with it
  1  every query word starts a word of the title
  2  every query word is somewhere in the title
  3  every query word is somewhere in the title or the subtitle (and hidden keywords)
Ties break by kind (lesson, section, topic, graph), then alphabetically by title.
Case and accents are ignored, and every query word has to match.
Content outside the user's level is still found; each hit carries its `level` so the
popup can label it (e.g. "Calc 2 · Lesson").
"""
import re
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from typing import Any

from app.content import store

KINDS = ("lesson", "section", "topic", "graph")
KIND_LABELS = {"lesson": "Lesson", "section": "Section", "topic": "Topic", "graph": "Graph"}

_WORD_SPLIT = re.compile(r"[^0-9a-z]+")


@dataclass(frozen=True)
class SearchHit:
    kind: str           # one of KINDS
    title: str
    subtitle: str
    target: Any         # lesson id, (lesson id, heading index), topic id or graph id
    level: str = field(default="calc1", compare=False)   # shown as "Calc 2" when out of level


def normalize(text):
    """Lower case with accents removed: 'Fórmula' -> 'formula'."""
    decomposed = unicodedata.normalize("NFKD", text or "")
    return "".join(c for c in decomposed if not unicodedata.combining(c)).casefold()


def _plain(text):
    """Heading text without the $...$ math markers or backslash commands."""
    return re.sub(r"\\([A-Za-z]+)", r"\1", (text or "").replace("$", "")).strip()


class _Entry:
    __slots__ = ("hit", "title", "title_words", "rest")

    def __init__(self, hit, keywords=""):
        self.hit = hit
        self.title = normalize(hit.title)
        self.title_words = [w for w in _WORD_SPLIT.split(self.title) if w]
        self.rest = normalize(f"{hit.subtitle} {keywords}")


def build_index(content=None, graphs=None):
    """Every searchable entry. `content` and `graphs` default to the app's own data."""
    if content is None:
        content = store()
    if graphs is None:
        from app.graph_registry import GRAPHS
        graphs = GRAPHS

    entries = []
    level_of = getattr(content, "level_of_lesson", lambda _lesson_id: "calc1")

    def walk(nodes, path):
        for n in nodes:
            if "children" in n:
                walk(n["children"], path + [n["title"]])
            elif content.lesson_exists(n["lesson"]):        # unwritten lessons stay hidden
                entries.append(_Entry(SearchHit("lesson", n["title"], " › ".join(path),
                                                n["lesson"], level_of(n["lesson"]))))
    walk(content.outline, [])

    for lesson_id, data in content.lessons.items():
        lesson_title = content.titles.get(lesson_id, lesson_id)
        headings = [b for b in data.get("blocks", []) if b.get("type") == "heading"]
        for i, b in enumerate(headings):
            entries.append(_Entry(SearchHit("section", _plain(b.get("text", "")),
                                            lesson_title, (lesson_id, i), level_of(lesson_id))))

    for t in content.topics:
        entries.append(_Entry(SearchHit("topic", t["name"], t.get("formula", ""), t["id"],
                                        t.get("level", "calc1")),
                              keywords=t["id"]))

    for g in graphs:
        if g.factory is None:                                # hidden from the gallery too
            continue
        entries.append(_Entry(SearchHit("graph", g.title, g.hint, g.id,
                                        getattr(g, "level", "calc1"))))
    return entries


@lru_cache(maxsize=1)
def _app_index():
    return build_index()


def _score(entry, query, words):
    if entry.title.startswith(query):
        return 0
    if all(any(tw.startswith(w) for tw in entry.title_words) for w in words):
        return 1
    if all(w in entry.title for w in words):
        return 2
    if all(w in entry.title or w in entry.rest for w in words):
        return 3
    return None


def search(query, limit=12, index=None):
    """The best `limit` hits for `query`, best first. An empty query finds nothing."""
    query = " ".join(normalize(query).split())
    if not query:
        return []
    words = query.split()
    ranked = []
    for e in (_app_index() if index is None else index):
        s = _score(e, query, words)
        if s is not None:
            ranked.append((s, KINDS.index(e.hit.kind), e.title, e.hit))
    ranked.sort(key=lambda r: r[:3])
    return [r[3] for r in ranked[:limit]]
