# app/content.py
"""All topic, outline and lesson data, read from disk once per run.

The first call to `store()` reads every JSON file. After that every screen gets the
same in-memory copy. A broken file is skipped and recorded in `store().errors`, so
one typo can't stop the app from opening; main.py shows those errors to the user.
"""
import json
import logging
from functools import lru_cache
from pathlib import Path

from app.paths import resource_root

APP_DIR = resource_root() / "app"      # also right inside the built .exe bundle
CONTENT_DIR = APP_DIR / "content"
LESSONS_DIR = APP_DIR / "lessons"
OUTLINE_PATH = LESSONS_DIR / "outline.json"

COMING_SOON = {"blocks": [{"type": "text", "text": "Lesson coming soon."}]}

log = logging.getLogger(__name__)

# Difficulty levels. Content is tagged calc1 or calc2, and so is the user's setting:
# Calc 1 is just calc1 content, Calc 2 is everything (it builds on Calc 1).
LEVELS = ("calc1", "calc2")
LEVEL_LABELS = {"calc1": "Calc 1", "calc2": "Calc 2"}
CALC2_SOURCES = {"techniques"}        # card files whose cards default to calc2
# Card files that aren't flashcards (reference material); the quiz skips them too.
NON_CARD_SOURCES = {"unit1_foundations", "unit2_unit_circle", "extra_rules"}


def normalize_level(value):
    """The old "both" setting (and "both" in saved quiz history) now means Calc 2."""
    return "calc2" if value == "both" else value


def level_includes(current, level):
    """True if content tagged `level` belongs to the user's setting `current`:
    Calc 1 holds only calc1 content, Calc 2 holds everything."""
    return level == "calc1" or normalize_level(current) == "calc2"


def iter_leaves(nodes):
    """Yield every leaf node (one without 'children'), however deeply nested."""
    for n in nodes:
        if "children" in n:
            yield from iter_leaves(n["children"])
        else:
            yield n


class ContentStore:
    def __init__(self, content_dir=CONTENT_DIR, lessons_dir=LESSONS_DIR):
        self.errors = []                       # (file path, message) for each broken file
        self._lessons_dir = Path(lessons_dir)

        # topics: every content/**/*.json file is a list of topic cards
        self.topics = []
        self.cards_without_level = []          # ids whose "level" was defaulted (the validator flags them)
        for f in sorted(Path(content_dir).rglob("*.json")):
            items = self._read(f, expect=list)
            for t in items or []:
                t["source"] = f.stem          # e.g. "unit1_foundations"
                if "level" not in t:
                    t["level"] = "calc2" if f.stem in CALC2_SOURCES else "calc1"
                    self.cards_without_level.append(t.get("id"))
            self.topics.extend(items or [])
        self.topics_by_id = {t["id"]: t for t in self.topics}

        # outline: the Learn sidebar tree
        self.outline = self._read(self._lessons_dir / "outline.json", expect=list) or []
        self.titles = {leaf["lesson"]: leaf["title"] for leaf in iter_leaves(self.outline)}

        # levels and quiz units. A node's "level" / "unit" applies to everything under it;
        # the nearest one wins. Without a "unit", a lesson's unit is its top-level group.
        self.lesson_level = {}                 # lesson id -> "calc1" / "calc2" (tagged leaves only)
        self.lesson_unit = {}                  # lesson id -> unit name, e.g. "Techniques"
        self.units = []                        # unit names in outline order

        def walk(nodes, level, unit):
            for n in nodes:
                lvl = n.get("level", level)
                u = n.get("unit", unit or n.get("title"))
                if "children" in n:
                    walk(n["children"], lvl, u)
                elif "lesson" in n:
                    if lvl:
                        self.lesson_level[n["lesson"]] = lvl
                    self.lesson_unit[n["lesson"]] = u
                    if u not in self.units:
                        self.units.append(u)
        walk(self.outline, None, None)

        # lessons: only the ones in the outline that have a readable file
        self.lessons = {}
        for lesson_id in self.titles:
            path = self._lessons_dir / f"{lesson_id}.json"
            if path.exists():
                data = self._read(path, expect=dict)
                if data is not None:
                    self.lessons[lesson_id] = data

        # {topic_id: lesson_id}. If a topic is in several lessons, the first wins.
        self.topic_lesson = {}
        for lesson_id, data in self.lessons.items():
            for block in data.get("blocks", []):
                if block.get("type") == "topic":
                    self.topic_lesson.setdefault(block.get("id"), lesson_id)

    def _read(self, path, expect):
        """Parsed JSON, or None (with the problem recorded) if the file is broken."""
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except json.JSONDecodeError as e:
            self._error(path, f"line {e.lineno}, column {e.colno}: {e.msg}")
            return None
        except OSError as e:
            self._error(path, str(e))
            return None
        if not isinstance(data, expect):
            self._error(path, f"expected a JSON {'list' if expect is list else 'object'} "
                              f"at the top level, found {type(data).__name__}")
            return None
        return data

    def _error(self, path, message):
        try:
            shown = path.relative_to(APP_DIR.parent)
        except ValueError:
            shown = path
        self.errors.append((str(shown), message))
        log.error("Skipped %s: %s", shown, message)

    def lesson_exists(self, lesson_id):
        return lesson_id in self.lessons

    def lesson(self, lesson_id):
        return self.lessons.get(lesson_id, COMING_SOON)

    def level_of_lesson(self, lesson_id):
        return self.lesson_level.get(lesson_id, "calc1")

    def card_unit(self, topic):
        """The quiz unit of a topic card: its lesson's unit, else its category ("Trig")."""
        lesson_id = self.topic_lesson.get(topic.get("id"))
        if lesson_id in self.lesson_unit:
            return self.lesson_unit[lesson_id]
        return topic.get("category", "").title()

    def unit_levels(self):
        """{unit: set of levels of its lessons}, e.g. {"Techniques": {"calc2"}}."""
        out = {u: set() for u in self.units}
        for lesson_id, unit in self.lesson_unit.items():
            out[unit].add(self.level_of_lesson(lesson_id))
        return out


@lru_cache(maxsize=1)
def store():
    """The shared ContentStore, built on first use."""
    return ContentStore()


# --- shortcuts used around the app ---
def load_all():
    return list(store().topics)


def load_outline():
    return store().outline


def lesson_exists(lesson_id):
    """True if the lesson has been written (its JSON file exists and is readable)."""
    return store().lesson_exists(lesson_id)


def load_lesson(lesson_id):
    return store().lesson(lesson_id)


def topic_to_lesson():
    return dict(store().topic_lesson)


def search(query, topics=None):
    topics = load_all() if topics is None else topics
    q = query.strip().lower()
    if not q:
        return topics
    return [t for t in topics if q in t["name"].lower() or q in t["id"].lower()]
