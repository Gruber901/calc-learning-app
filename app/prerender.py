"""Fill the math image cache for every lesson, so lessons open instantly.

main.py starts this in the background: python -m app.prerender
It can also be run by hand. It only writes PNG files and needs no Qt.
"""
from concurrent.futures import ProcessPoolExecutor

from app.content import load_all, load_lesson, load_outline, iter_leaves
from app.widgets import figures
from app.widgets.math_cache import LESSON_TEXT, MATH_PATTERN as _MATH, cache_path, ensure_png

# Font sizes the widgets use (RichLabel default, lesson headings, MathLabel default).
TEXT_SIZE, HEADING_SIZE, FORMULA_SIZE = 18, 22, 24


def collect_snippets():
    """(tex, fontsize, color) for every math piece in every lesson, in outline order."""
    topics = {t["id"]: t for t in load_all()}
    seen, out = set(), []

    def add(tex, size):
        item = (tex, size, LESSON_TEXT)
        if isinstance(tex, str) and item not in seen:
            seen.add(item)
            out.append(item)

    def add_text(text, size=TEXT_SIZE):
        for m in _MATH.finditer(text or ""):
            add(m.group(1), size)

    def add_topic(tid):
        topic = topics.get(tid)
        if topic and topic.get("latex"):
            tex = topic["latex"]
            for line in ([tex] if isinstance(tex, str) else tex):   # list = stacked lines
                add(line, FORMULA_SIZE)

    for leaf in iter_leaves(load_outline()):
        for b in load_lesson(leaf["lesson"])["blocks"]:
            kind = b["type"]
            if kind == "text":
                add_text(b["text"])
            elif kind == "heading":
                add_text(b["text"], HEADING_SIZE)
            elif kind == "question":
                for s in [b["prompt"], *b["choices"], b.get("feedback", "")]:
                    add_text(s)
            elif kind == "example":
                add_text(b["problem"])
                add_text(b["solution"])
            elif kind == "topic":
                add_topic(b["id"])
            elif kind == "summary":
                for tid in b.get("ids", []):
                    add_topic(tid)

    # quiz card questions (app/quiz.py): the prompt, right answer and hand-written
    # wrong answers. Automatic wrong answers are other cards' answers, so they're here too.
    from app.quiz import quiz_cards
    for card in quiz_cards():
        if card.get("name_latex"):
            add(card["name_latex"], TEXT_SIZE)
        tex = card["latex"]
        add(tex if isinstance(tex, str) else tex[0], TEXT_SIZE)
        for wrong in card.get("distractors", []):
            add(wrong, TEXT_SIZE)
    return out


def collect_figures():
    """(spec, background) for every figure in every lesson. Figure blocks sit on the
    page; example and question figures sit on cards (the default background)."""
    from app.styles import PALETTE
    out = []
    for leaf in iter_leaves(load_outline()):
        for b in load_lesson(leaf["lesson"])["blocks"]:
            if b.get("figure"):
                item = (b["figure"], PALETTE["paper"] if b["type"] == "figure" else None)
                if item not in out:
                    out.append(item)
    return out


def _render_figure(item):
    spec, bg = item
    try:
        figures.ensure_png(spec, bg=bg)
    except Exception:      # a bad figure: the lesson just leaves it out
        pass


def _render(item):
    try:
        ensure_png(*item)
    except Exception:      # bad LaTeX: the app shows it as plain text instead
        pass


def main():
    """python -m app.prerender [--out DIR]   (--out: render into DIR, used by build.ps1)"""
    import os
    import sys
    if "--out" in sys.argv:
        out = sys.argv[sys.argv.index("--out") + 1]
        os.makedirs(out, exist_ok=True)
        os.environ["CALC_APP_CACHE_DIR"] = os.path.abspath(out)   # worker processes inherit it
    todo = [s for s in collect_snippets() if not cache_path(*s).exists()]
    figs = [(f, bg) for f, bg in collect_figures() if not figures.cached(f, bg=bg)]
    if todo or figs:
        with ProcessPoolExecutor(max_workers=2) as pool:
            list(pool.map(_render, todo, chunksize=8))
            list(pool.map(_render_figure, figs))
    print(f"prerender: {len(todo)} rendered, {len(figs)} figures")


if __name__ == "__main__":
    main()
