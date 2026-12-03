"""Quiz questions, quiz building, grading and history. No Qt code, so it's easy to test.

Questions come from two places:
- every `question` block in a written lesson (id "lesson_id#n", n counting from 1), and
- every flashcard with `latex`: "Which is the <name>?" with the card's latex as the answer
  (the first line if the latex is a list). Wrong choices come from the card's own
  `distractors` first, then from the latex of other cards in the same unit and level.

A question's unit is its lesson's unit in outline.json (Derivatives, Integrals,
Techniques, Trig). History is a JSON list in app_data_dir()/quiz_history.json, and
`weak_topics()` turns it into the topics to review.
"""
import json
import logging
import math
import random
from dataclasses import dataclass, field, replace
from datetime import datetime, timedelta
from typing import Optional

from app.content import NON_CARD_SOURCES, level_includes, store
from app.paths import app_data_dir

LENGTHS = (5, 10, 20)
CARD_CHOICES = 4             # right answer + up to 3 wrong ones
HISTORY_CAP = 200            # quizzes kept in the history file
WEAK_DAYS = 30               # weak topics look at this many days of history
WEAK_MIN_ATTEMPTS = 3        # ...and need this many answers before they count
WEAK_SHARE = 0.3             # "Focus on weak topics" doubles the weight of the weakest 30%
UNIT_KEY = "unit:"           # stat key prefix for lesson questions, which have no topic

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class Question:
    id: str
    unit: str
    level: str
    prompt: str              # text with $math$
    choices: tuple           # texts with $math$
    answer: int              # index into choices
    feedback: str = ""
    source: str = "lesson"   # "lesson" or "card"
    topic_ids: tuple = ()
    lesson_id: Optional[str] = None
    figure: object = field(default=None, compare=False)   # lesson figure spec (dict or list)

    def stat_keys(self):
        return stat_keys(self.topic_ids, self.unit)


def stat_keys(topic_ids, unit):
    """What a result counts toward: its topics, or its unit when it has none."""
    return list(topic_ids) or [UNIT_KEY + unit]


# --- building questions ---
def lesson_questions(content=None):
    content = content or store()
    out = []
    for lesson_id, data in content.lessons.items():
        n = 0
        for b in data.get("blocks", []):
            if b.get("type") != "question":
                continue
            n += 1
            out.append(Question(
                id=f"{lesson_id}#{n}", unit=content.lesson_unit.get(lesson_id, "Other"),
                level=content.level_of_lesson(lesson_id), prompt=b["prompt"],
                choices=tuple(b["choices"]), answer=b["answer"], feedback=b.get("feedback", ""),
                source="lesson", lesson_id=lesson_id, figure=b.get("figure")))
    return out


def _first_line(latex):
    if isinstance(latex, str):
        return latex
    return latex[0] if latex else ""


def quiz_cards(content=None):
    """Flashcards that can become questions: real cards (not reference files) with latex."""
    content = content or store()
    return [t for t in content.topics
            if t.get("source") not in NON_CARD_SOURCES and _first_line(t.get("latex"))]


def card_question(card, cards, content=None, rng=None):
    """One question for `card`; `cards` is the pool for automatic wrong choices."""
    content = content or store()
    rng = rng or random
    right = _first_line(card["latex"])
    unit, lvl = content.card_unit(card), card.get("level", "calc1")

    wrong = []

    def take(candidates):
        for tex in candidates:
            if len(wrong) >= CARD_CHOICES - 1:
                return
            if tex and tex != right and tex not in wrong:
                wrong.append(tex)

    take(card.get("distractors", []))
    others = [c for c in cards if c["id"] != card["id"] and c.get("level", "calc1") == lvl]
    same_unit = [_first_line(c["latex"]) for c in others if content.card_unit(c) == unit]
    rng.shuffle(same_unit)
    take(same_unit)
    rest = [_first_line(c["latex"]) for c in others if content.card_unit(c) != unit]
    rng.shuffle(rest)                       # only if the unit is too small
    take(rest)

    name = f"${card['name_latex']}$" if card.get("name_latex") else card["name"]
    return Question(
        id=f"card:{card['id']}", unit=unit, level=lvl, prompt=f"Which is the {name}?",
        choices=tuple(f"${t}$" for t in [right] + wrong), answer=0,
        feedback=card.get("explanation", ""), source="card", topic_ids=(card["id"],),
        lesson_id=content.topic_lesson.get(card["id"]))


def card_questions(content=None, rng=None):
    content = content or store()
    cards = quiz_cards(content)
    return [card_question(c, cards, content, rng) for c in cards]


def all_questions(content=None, rng=None):
    return lesson_questions(content) + card_questions(content, rng)


def shuffle_choices(q, rng=None):
    rng = rng or random
    order = list(range(len(q.choices)))
    rng.shuffle(order)
    return replace(q, choices=tuple(q.choices[i] for i in order), answer=order.index(q.answer))


def _weighted_sample(items, weights, k, rng):
    """k items without repeats; heavier items are more likely (Efraimidis-Spirakis)."""
    keyed = sorted(((rng.random() ** (1.0 / w), i) for i, w in enumerate(weights)), reverse=True)
    return [items[i] for _key, i in keyed[:k]]


def weak_set(history, now=None):
    """Stat keys in the weakest WEAK_SHARE of everything with enough attempts."""
    acc = topic_accuracy(history, now)
    ranked = sorted(acc, key=lambda k: (acc[k][0] / acc[k][1], k))
    return set(ranked[:math.ceil(WEAK_SHARE * len(ranked))])


def build_quiz(units, length, level, weak_bias=False, history=None, rng=None,
               content=None, questions=None, now=None):
    """A list of `length` (or fewer) shuffled questions from `units` at `level`.

    Half come from lessons and half from cards when both have enough. With `weak_bias`,
    questions on the weakest 30% of topics (from `history`) are twice as likely."""
    rng = rng or random.Random()
    if questions is None:
        questions = all_questions(content, rng)
    units = set(units)
    pool = [q for q in questions if q.unit in units and level_includes(level, q.level)]

    weak = set()
    if weak_bias:
        weak = weak_set(load_history() if history is None else history, now)

    def weights(qs):
        return [2.0 if weak.intersection(q.stat_keys()) else 1.0 for q in qs]

    lessons = [q for q in pool if q.source == "lesson"]
    cards = [q for q in pool if q.source != "lesson"]
    n_cards = min(len(cards), length // 2)
    n_lessons = min(len(lessons), length - n_cards)
    n_cards = min(len(cards), length - n_lessons)      # cards fill in if lessons run short
    picked = (_weighted_sample(lessons, weights(lessons), n_lessons, rng)
              + _weighted_sample(cards, weights(cards), n_cards, rng))
    rng.shuffle(picked)
    return [shuffle_choices(q, rng) for q in picked]


def reshuffle(questions, rng=None):
    """The same questions in a new order with new choice orders ("Retake missed")."""
    rng = rng or random.Random()
    qs = list(questions)
    rng.shuffle(qs)
    return [shuffle_choices(q, rng) for q in qs]


# --- grading ---
def grade(questions, answers):
    """One result per question; `answers` holds the chosen index or None (unanswered)."""
    return [{"question_id": q.id, "topic_ids": list(q.topic_ids), "unit": q.unit,
             "correct": a == q.answer} for q, a in zip(questions, answers)]


def unit_scores(results):
    """{unit: (correct, total)} in the order units first appear."""
    out = {}
    for r in results:
        right, total = out.get(r["unit"], (0, 0))
        out[r["unit"]] = (right + bool(r["correct"]), total + 1)
    return out


# --- history ---
def history_path():
    """Replaced in tests (tests/conftest.py)."""
    return app_data_dir() / "quiz_history.json"


def load_history():
    path = history_path()
    if not path.exists():
        return []
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as e:
        log.warning("Couldn't read quiz history %s: %s", path, e)
        return []
    return data if isinstance(data, list) else []


def save_quiz(level, units, results, now=None):
    """Append one finished quiz to the history file (keeping the last HISTORY_CAP)."""
    entry = {"date": (now or datetime.now()).isoformat(timespec="seconds"),
             "level": level, "units": list(units), "results": list(results)}
    history = (load_history() + [entry])[-HISTORY_CAP:]
    path = history_path()
    tmp = path.with_suffix(".tmp")
    tmp.write_text(json.dumps(history, indent=1), encoding="utf-8")
    tmp.replace(path)                     # never leaves a half-written file
    return entry


def topic_accuracy(history, now=None, days=WEAK_DAYS, min_attempts=WEAK_MIN_ATTEMPTS):
    """{stat key: (correct, attempts)} over the last `days` days, for keys with enough
    attempts. A key is a topic id, or "unit:<unit>" for lesson questions."""
    cutoff = (now or datetime.now()) - timedelta(days=days)
    counts = {}
    for quiz in history:
        try:
            when = datetime.fromisoformat(quiz["date"])
        except (KeyError, TypeError, ValueError):
            continue
        if when < cutoff:
            continue
        for r in quiz.get("results", []):
            for key in stat_keys(r.get("topic_ids", []), r.get("unit", "")):
                right, total = counts.get(key, (0, 0))
                counts[key] = (right + bool(r.get("correct")), total + 1)
    return {k: v for k, v in counts.items() if v[1] >= min_attempts}


@dataclass(frozen=True)
class WeakTopic:
    key: str                 # topic id or "unit:<unit>"
    name: str                # "Chain Rule", or the unit name
    unit: str
    level: str
    correct: int
    attempts: int

    @property
    def accuracy(self):
        return self.correct / self.attempts


def describe_key(key, content=None):
    """(name, unit, level) for a stat key."""
    content = content or store()
    if key.startswith(UNIT_KEY):
        unit = key[len(UNIT_KEY):]
        levels = content.unit_levels().get(unit, {"calc1"})
        return unit, unit, "calc1" if "calc1" in levels else sorted(levels)[0]
    topic = content.topics_by_id.get(key)
    if topic is None:
        return key, "", "calc1"
    return topic["name"], content.card_unit(topic), topic.get("level", "calc1")


def weak_topics(n=3, history=None, now=None, level="calc2", content=None):
    """The `n` lowest-accuracy topics (below 100%) at `level`, lowest first."""
    history = load_history() if history is None else history
    out = []
    for key, (right, total) in topic_accuracy(history, now).items():
        if right == total:
            continue                     # never missed: not weak
        name, unit, lvl = describe_key(key, content)
        if level_includes(level, lvl):
            out.append(WeakTopic(key, name, unit, lvl, right, total))
    out.sort(key=lambda w: (w.accuracy, -w.attempts, w.name))
    return out[:n]
