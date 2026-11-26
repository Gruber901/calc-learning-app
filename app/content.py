# app/content.py
import json
from pathlib import Path

APP_DIR = Path(__file__).resolve().parent
CONTENT_DIR = APP_DIR / "content"
LESSONS_DIR = APP_DIR / "lessons"
OUTLINE_PATH = LESSONS_DIR / "outline.json"

def load_all():
    topics = []
    for f in CONTENT_DIR.rglob("*.json"):
        items = json.loads(f.read_text(encoding="utf-8"))
        for t in items:
            t["source"] = f.stem          # e.g. "unit1_foundations"
        topics.extend(items)
    return topics


def load_outline():
    return json.loads(OUTLINE_PATH.read_text(encoding="utf-8"))


def iter_leaves(nodes):
    """Yield every leaf node (one without 'children'), however deeply nested."""
    for n in nodes:
        if "children" in n:
            yield from iter_leaves(n["children"])
        else:
            yield n


def lesson_exists(lesson_id):
    """True if the lesson has been written (its JSON file exists)."""
    return bool(lesson_id) and (LESSONS_DIR / f"{lesson_id}.json").exists()


def load_lesson(lesson_id):
    path = LESSONS_DIR / f"{lesson_id}.json"
    if not path.exists():
        return {"blocks": [{"type": "text", "text": "Lesson coming soon."}]}
    return json.loads(path.read_text(encoding="utf-8"))


def topic_to_lesson():
    """{topic_id: lesson_id}. If a Topic is in several lessons, the first wins."""
    mapping = {}
    for leaf in iter_leaves(load_outline()):
        for block in load_lesson(leaf["lesson"])["blocks"]:
            if block["type"] == "topic":
                mapping.setdefault(block["id"], leaf["lesson"])
    return mapping


def search(query, topics=None):
    topics = load_all() if topics is None else topics
    q = query.strip().lower()
    if not q:
        return topics
    return [t for t in topics if q in t["name"].lower() or q in t["id"].lower()]


def group_by_category(topics):
    groups = {}
    for t in topics:
        groups.setdefault(t["category"], []).append(t)
    return groups
