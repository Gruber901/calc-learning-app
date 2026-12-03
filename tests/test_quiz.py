"""Quiz (app/quiz.py): card questions, level filtering, weak topics and history."""
import json
import random
from datetime import datetime, timedelta

from app import quiz
from app.content import NON_CARD_SOURCES, store
from tools.validate_content import NO_DISTRACTORS

NOW = datetime(2026, 11, 27, 12, 0)


# --- card questions ---
def test_card_choices_have_the_answer_once_and_no_duplicates():
    for seed in range(5):
        for q in quiz.card_questions(rng=random.Random(seed)):
            right = q.choices[q.answer]
            assert q.choices.count(right) == 1, q.id
            assert len(set(q.choices)) == len(q.choices), q.id
            assert len(q.choices) >= 2, q.id
            shuffled = quiz.shuffle_choices(q, random.Random(seed))
            assert shuffled.choices[shuffled.answer] == right
            assert sorted(shuffled.choices) == sorted(q.choices)


def test_hand_written_distractors_come_first():
    card = store().topics_by_id["d-tan"]
    q = quiz.card_question(card, quiz.quiz_cards(), rng=random.Random(0))
    assert q.choices[q.answer] == f"${card['latex']}$"
    assert set(q.choices) - {q.choices[q.answer]} == {f"${d}$" for d in card["distractors"]}
    assert q.prompt.startswith("Which is the $") and q.lesson_id == "derivatives-trig"


def test_cards_without_distractors_borrow_from_their_unit_and_level():
    card = store().topics_by_id["int-power"]
    assert "distractors" not in card
    q = quiz.card_question(card, quiz.quiz_cards(), rng=random.Random(0))
    same = {f"${quiz._first_line(t['latex'])}$" for t in quiz.quiz_cards()
            if store().card_unit(t) == "Integrals" and t["level"] == "calc1"}
    assert len(q.choices) == quiz.CARD_CHOICES and set(q.choices) <= same


def test_list_latex_cards_use_their_first_line():
    card = store().topics_by_id["int-trig-sub-table"]
    q = quiz.card_question(card, quiz.quiz_cards(), rng=random.Random(0))
    assert q.choices[q.answer] == f"${card['latex'][0]}$"
    assert q.unit == "Techniques" and q.level == "calc2"


def test_every_hand_written_card_has_three_distractors():
    for t in store().topics:
        if t.get("latex") and t["source"] not in NON_CARD_SOURCES and t["id"] not in NO_DISTRACTORS:
            assert len(t.get("distractors", [])) == 3, t["id"]


def test_lesson_questions_ids_units_and_levels():
    qs = {q.id: q for q in quiz.lesson_questions()}
    first = qs["by-parts#1"]
    assert first.unit == "Techniques" and first.level == "calc2" and first.lesson_id == "by-parts"
    assert qs["ftc#1"].unit == "Integrals" and qs["ftc#1"].level == "calc1"
    blocks = [b for b in store().lesson("ftc")["blocks"] if b["type"] == "question"]
    assert qs["ftc#1"].prompt == blocks[0]["prompt"]
    assert sum(1 for i in qs if i.startswith("ftc#")) == len(blocks)


# --- building a quiz ---
ALL_UNITS = ["Derivatives", "Integrals", "Techniques", "Trig"]


def test_build_quiz_length_no_repeats_and_half_lessons():
    qs = quiz.build_quiz(ALL_UNITS, 20, "calc2", rng=random.Random(3))
    assert len(qs) == 20 and len({q.id for q in qs}) == 20
    assert sum(q.source == "lesson" for q in qs) == 10


def test_level_filtering():
    calc1 = quiz.build_quiz(ALL_UNITS, 20, "calc1", rng=random.Random(1))
    calc2 = quiz.build_quiz(ALL_UNITS, 20, "calc2", rng=random.Random(1))
    assert calc1 and all(q.level == "calc1" and q.unit != "Techniques" for q in calc1)
    assert calc2
    wide = quiz.build_quiz(ALL_UNITS, 500, "calc2", rng=random.Random(1))   # Calc 2 draws from everything
    assert {q.level for q in wide} == {"calc1", "calc2"} and "Techniques" in {q.unit for q in wide}


def test_unit_filtering_and_short_pools():
    qs = quiz.build_quiz(["Trig"], 20, "calc2", rng=random.Random(1))
    assert {q.unit for q in qs} == {"Trig"}
    trig_total = sum(1 for q in quiz.all_questions() if q.unit == "Trig")
    assert len(qs) == min(20, trig_total)             # cards fill in for missing lesson questions
    assert quiz.build_quiz([], 10, "calc2") == []


def test_weak_bias_favours_weak_topics():
    history = [_quiz(NOW, [("card:d-chain", ["d-chain"], "Derivatives", False)] * 3
                     + [("card:d-power", ["d-power"], "Derivatives", True)] * 3)]
    assert quiz.weak_set(history, NOW) == {"d-chain"}
    hits = {False: 0, True: 0}
    for seed in range(300):
        for bias in (False, True):
            qs = quiz.build_quiz(["Derivatives"], 5, "calc2", weak_bias=bias,
                                 history=history, rng=random.Random(seed), now=NOW)
            hits[bias] += any(q.id == "card:d-chain" for q in qs)
    assert hits[True] > hits[False] * 1.3


def test_grade_and_unit_scores():
    qs = quiz.build_quiz(ALL_UNITS, 5, "calc2", rng=random.Random(5))
    answers = [q.answer for q in qs[:3]] + [None, (qs[4].answer + 1) % len(qs[4].choices)]
    results = quiz.grade(qs, answers)
    assert [r["correct"] for r in results] == [True, True, True, False, False]
    scores = quiz.unit_scores(results)
    assert sum(t for _r, t in scores.values()) == 5 and sum(r for r, _t in scores.values()) == 3


# --- weak topics ---
def _quiz(when, results, lvl="calc2"):
    return {"date": when.isoformat(timespec="seconds"), "level": lvl, "units": [],
            "results": [{"question_id": qid, "topic_ids": tids, "unit": unit, "correct": ok}
                        for qid, tids, unit, ok in results]}


def test_weak_topics_math():
    chain = [("card:d-chain", ["d-chain"], "Derivatives", ok) for ok in (False, False, True)]
    power = [("card:d-power", ["d-power"], "Derivatives", ok) for ok in (True, True, False, True)]
    perfect = [("card:d-exp", ["d-exp"], "Derivatives", True)] * 5
    too_few = [("card:d-ln", ["d-ln"], "Derivatives", False)] * 2
    lesson = [("by-parts#1", [], "Techniques", ok) for ok in (False, True, True)]
    old = [("card:d-sin", ["d-sin"], "Derivatives", False)] * 5
    history = [_quiz(NOW - timedelta(days=2), chain + power + perfect + too_few + lesson),
               _quiz(NOW - timedelta(days=31), old)]

    acc = quiz.topic_accuracy(history, NOW)
    assert acc == {"d-chain": (1, 3), "d-power": (3, 4), "d-exp": (5, 5), "unit:Techniques": (2, 3)}

    weak = quiz.weak_topics(n=3, history=history, now=NOW)
    assert [(w.key, w.name) for w in weak] == [("d-chain", "Chain Rule"),
                                               ("unit:Techniques", "Techniques"),
                                               ("d-power", "Power Rule")]
    assert round(weak[0].accuracy, 3) == 0.333
    assert [w.key for w in quiz.weak_topics(n=1, history=history, now=NOW)] == ["d-chain"]
    calc1 = quiz.weak_topics(history=history, now=NOW, level="calc1")
    assert "unit:Techniques" not in [w.key for w in calc1]
    calc2 = quiz.weak_topics(history=history, now=NOW, level="calc2")       # Calc 2 is everything
    assert [w.key for w in calc2] == ["d-chain", "unit:Techniques", "d-power"]


# --- history file ---
def test_history_round_trip_and_cap(monkeypatch):
    assert quiz.load_history() == []
    results = [{"question_id": "ftc#1", "topic_ids": [], "unit": "Integrals", "correct": True}]
    entry = quiz.save_quiz("calc1", ["Integrals"], results, now=NOW)
    assert quiz.load_history() == [entry]
    assert entry == {"date": "2026-11-27T12:00:00", "level": "calc1", "units": ["Integrals"],
                     "results": results}
    assert json.loads(quiz.history_path().read_text(encoding="utf-8")) == [entry]

    monkeypatch.setattr(quiz, "HISTORY_CAP", 3)
    for i in range(5):
        quiz.save_quiz("calc2", [str(i)], [], now=NOW)
    assert [h["units"] for h in quiz.load_history()] == [["2"], ["3"], ["4"]]


def test_broken_history_file_reads_as_empty():
    quiz.history_path().write_text("{not json", encoding="utf-8")
    assert quiz.load_history() == []
