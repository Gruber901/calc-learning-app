"""Check every topic, lesson, outline and graph entry for mistakes.

    python -m tools.validate_content

Run from the project root. Exits with status 1 if there are errors, so it can gate a build.
The same checks run as a test in tests/test_content.py.
"""
import sys

from matplotlib.mathtext import MathTextParser

from app.content import LEVELS, NON_CARD_SOURCES, ContentStore, iter_leaves
from app.widgets import figures
from app.widgets.math_cache import MATH_PATTERN

BLOCK_FIELDS = {                  # required fields for each lesson block type
    "text": ["text"],
    "heading": ["text"],
    "summary": ["ids"],
    "topic": ["id"],
    "question": ["prompt", "choices", "answer"],
    "example": ["problem", "solution"],
    "figure": ["figure"],
    "graph": ["id"],
}
TOPIC_FIELDS = ["id", "name", "category", "formula"]
MIN_DISTRACTORS = 3               # quiz cards need this many hand-written wrong answers...
NO_DISTRACTORS = {                # ...except these generic rules, which borrow from other cards
    "int-constant-multiple", "int-sum-difference", "int-du", "int-power",
}

_parser = MathTextParser("path")


def _bad_tex(tex):
    """The parse error message if mathtext can't draw `tex`, else None."""
    try:
        _parser.parse(f"${tex}$")
        return None
    except Exception as e:                       # ValueError for syntax errors
        return str(e).strip().splitlines()[-1] if str(e).strip() else type(e).__name__


def validate(store=None, graphs=None):
    """Return (errors, notes). Errors are real mistakes; notes are just information."""
    store = store or ContentStore()
    if graphs is None:
        from app.graph_registry import GRAPHS as graphs
    built_graphs = {g.id for g in graphs if g.factory}
    errors, notes = [], []
    err = errors.append

    for path, msg in store.errors:
        err(f"{path}: {msg}")

    # --- topics ---
    seen = set()
    for t in store.topics:
        where = f"topic {t.get('id', '?')} ({t.get('source', '?')}.json)"
        for f in TOPIC_FIELDS:
            if not t.get(f):
                err(f"{where}: missing '{f}'")
        if t.get("id") in seen:
            err(f"{where}: duplicate id")
        seen.add(t.get("id"))
        for r in t.get("related", []):
            if r not in store.topics_by_id:
                err(f"{where}: related id '{r}' doesn't exist")
        if t.get("id") in store.cards_without_level:
            err(f"{where}: missing 'level' (calc1 or calc2)")
        elif t.get("level") not in LEVELS:
            err(f"{where}: level {t.get('level')!r} must be one of {', '.join(LEVELS)}")
        wrong = t.get("distractors")
        if (t.get("latex") and t.get("source") not in NON_CARD_SOURCES
                and t.get("id") not in NO_DISTRACTORS
                and len(wrong if isinstance(wrong, list) else []) < MIN_DISTRACTORS):
            err(f"{where}: quiz card needs at least {MIN_DISTRACTORS} distractors")
        if wrong is not None:
            first = t.get("latex") if isinstance(t.get("latex"), str) else (t.get("latex") or [None])[0]
            if not (isinstance(wrong, list) and all(isinstance(d, str) and d for d in wrong)):
                err(f"{where}: distractors must be a list of latex strings")
                wrong = []
            if not first:
                err(f"{where}: has distractors but no latex to be the right answer")
            if first in wrong:
                err(f"{where}: a distractor is the same as the right answer")
            if len(set(wrong)) != len(wrong):
                err(f"{where}: duplicate distractors")
            for d in wrong:
                problem = _bad_tex(d)
                if problem:
                    err(f"{where}: distractor doesn't parse ({problem}): {d}")
        for field in ("latex", "name_latex"):
            tex = t.get(field)
            for line in ([tex] if isinstance(tex, str) else tex or []):
                problem = _bad_tex(line)
                if problem:
                    err(f"{where}: {field} doesn't parse ({problem}): {line}")

    # --- lessons ---
    for lesson_id, data in store.lessons.items():
        for i, b in enumerate(data.get("blocks", []), start=1):
            where = f"lesson {lesson_id}, block {i}"
            kind = b.get("type")
            if kind not in BLOCK_FIELDS:
                err(f"{where}: unknown block type '{kind}'")
                continue
            for f in BLOCK_FIELDS[kind]:
                if f not in b:
                    err(f"{where} ({kind}): missing '{f}'")
            ids = [b.get("id")] if kind == "topic" else b.get("ids", []) if kind == "summary" else []
            for tid in ids:
                if tid not in store.topics_by_id:
                    err(f"{where} ({kind}): topic id '{tid}' doesn't exist")
            if kind == "graph" and "id" in b and b["id"] not in built_graphs:
                err(f"{where} (graph): graph id '{b['id']}' isn't a built graph in GRAPHS")
            if kind == "question" and "choices" in b and "answer" in b:
                if not (isinstance(b["answer"], int) and 0 <= b["answer"] < len(b["choices"])):
                    err(f"{where} (question): answer {b['answer']!r} isn't a valid choice index")
            if "figure" in b:
                if kind not in ("figure", "example", "question"):
                    err(f"{where} ({kind}): only figure, example and question blocks can have a figure")
                for problem in figures.problems(b["figure"]):
                    err(f"{where} ({kind}): {problem}")
                for tex in figures.labels(b["figure"]):
                    problem = _bad_tex(tex)
                    if problem:
                        err(f"{where} ({kind}): figure label doesn't parse ({problem}): {tex}")
            texts = [b.get(k, "") for k in ("text", "prompt", "feedback", "problem", "solution")]
            texts += b.get("choices", []) if kind == "question" else []
            for text in texts:
                for m in MATH_PATTERN.finditer(text or ""):
                    problem = _bad_tex(m.group(1))
                    if problem:
                        err(f"{where} ({kind}): math doesn't parse ({problem}): ${m.group(1)}$")

    # --- outline ---
    for leaf in iter_leaves(store.outline):
        if "lesson" not in leaf or "title" not in leaf:
            err(f"outline: leaf {leaf} needs both 'title' and 'lesson'")
            continue
        if leaf["lesson"] not in store.lesson_level:
            err(f"outline: '{leaf['title']}' has no level (set \"level\" on it or a parent group)")
        elif store.lesson_level[leaf["lesson"]] not in LEVELS:
            err(f"outline: '{leaf['title']}' level {store.lesson_level[leaf['lesson']]!r} "
                f"must be one of {', '.join(LEVELS)}")
        if not store.lesson_exists(leaf["lesson"]):
            notes.append(f"outline: '{leaf['title']}' ({leaf['lesson']}) is not written yet")

    # --- graphs ---
    for g in graphs:
        if g.lesson_id and g.lesson_id not in store.titles:
            err(f"graph {g.id}: lesson_id '{g.lesson_id}' isn't in outline.json")
        if g.level not in LEVELS:
            err(f"graph {g.id}: level {g.level!r} must be one of {', '.join(LEVELS)}")
        if g.factory is None:
            notes.append(f"graph {g.id}: no widget yet (hidden from the gallery)")

    return errors, notes


def main():
    errors, notes = validate()
    for n in notes:
        print(f"  note: {n}")
    for e in errors:
        print(f"ERROR: {e}")
    print(f"\n{len(errors)} error(s), {len(notes)} note(s)")
    return 1 if errors else 0


if __name__ == "__main__":
    sys.exit(main())
