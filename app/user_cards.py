r"""Flashcards the user writes themself, kept in app_data_dir()/user_cards.json (no Qt).

    cards = user_cards.load()                      # [] if there's no file yet
    card = user_cards.add("Derivative of sinh x", r"\cosh x", is_math=True, note="")
    user_cards.update(card["id"], "...", "...", False, "")
    user_cards.delete(card["id"])

A card has the same fields the Flashcards screen draws for built-in cards: the front is
`name`, the back is `formula` (or `latex` when it's math) with `explanation` under it.
They play in the All and Custom decks at every level, and never in Quiz, Search or Learn.
"""
import json
import logging
import uuid

from app.math_symbols import UNICODE_TEX
from app.paths import app_data_dir

CATEGORY = "mine"
log = logging.getLogger(__name__)


def cards_path():
    """Replaced in tests (tests/conftest.py)."""
    return app_data_dir() / "user_cards.json"


def load():
    path = cards_path()
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        log.warning("Couldn't read your flashcards %s: %s", path, e)
        return []                     # the broken file stays until the next save
    if not isinstance(data, list):
        return []
    cards = [c for c in data if isinstance(c, dict) and c.get("id") and c.get("name")]
    for c in cards:
        c.setdefault("name_latex", front_latex(c["name"]))   # cards saved before fronts were math
    return cards


_ESCAPES = {"\\": r"\backslash ", "{": r"\{", "}": r"\}", "$": r"\$", "%": r"\%",
            "#": r"\#", "&": r"\&", "_": r"\_", " ": r"\ "}


def front_latex(name):
    """The front drawn in the math font, like the built-in cards' `name_latex`
    (e.g. "Product Rule" → \\mathrm{Product\\ Rule}). Symbols from the editor's symbol
    bar become their commands ("Area of π" → \\mathrm{Area\\ of\\ }\\pi), since some
    glyphs draw wrong inside \\mathrm. "" if mathtext can't draw it, and the card
    falls back to plain text."""
    from app.widgets.math_cache import bad_tex     # matplotlib: only loaded when needed
    name = name.strip()
    if not name:
        return ""
    parts, run = [], ""
    for ch in name:
        if ch in UNICODE_TEX:
            if run:
                parts.append(r"\mathrm{" + run + "}")
                run = ""
            parts.append(UNICODE_TEX[ch] + " ")
        else:
            run += _ESCAPES.get(ch, ch)
    if run:
        parts.append(r"\mathrm{" + run + "}")
    tex = "".join(parts).strip()
    return "" if bad_tex(tex) else tex


def _save(cards):
    path = cards_path()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(cards, indent=1, ensure_ascii=False), encoding="utf-8")
    tmp.replace(path)                 # never leaves a half-written file


def _card(card_id, front, answer, is_math, note):
    card = {"id": card_id, "name": front.strip(), "name_latex": front_latex(front),
            "formula": answer.strip(), "explanation": note.strip(),
            "category": CATEGORY, "user": True}
    if is_math:
        card["latex"] = answer.strip()
    return card


def add(front, answer, is_math, note=""):
    cards = load()
    ids = {c["id"] for c in cards}
    card_id = f"user-{uuid.uuid4().hex[:8]}"
    while card_id in ids:
        card_id = f"user-{uuid.uuid4().hex[:8]}"
    card = _card(card_id, front, answer, is_math, note)
    _save(cards + [card])
    return card


def update(card_id, front, answer, is_math, note=""):
    cards = load()
    for i, c in enumerate(cards):
        if c["id"] == card_id:
            cards[i] = _card(card_id, front, answer, is_math, note)
            _save(cards)
            return cards[i]
    raise KeyError(card_id)


def delete(card_id):
    _save([c for c in load() if c["id"] != card_id])


def is_user_card(card):
    return bool(card.get("user"))
