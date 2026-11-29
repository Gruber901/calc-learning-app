"""Content integrity: the real content passes, and the loader/validator catch mistakes."""
import json

from app.content import ContentStore
from tools.validate_content import _bad_tex, validate


def test_real_content_has_no_errors():
    errors, _notes = validate()
    assert errors == []


def _write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(data if isinstance(data, str) else json.dumps(data), encoding="utf-8")


def _small_store(tmp_path, lesson_blocks, topics=None, extra_files=None, group_level="calc1"):
    topics = topics or [{"id": "power", "name": "Power Rule", "category": "derivatives",
                         "level": "calc1", "formula": "d/dx x^n = n x^(n-1)", "latex": r"x^n",
                         "distractors": [r"x^{n+1}", r"n x^n", r"x^{n-1}"], "related": []}]
    _write(tmp_path / "content" / "d.json", topics)
    _write(tmp_path / "lessons" / "outline.json",
           [{"title": "Group", "level": group_level,
             "children": [{"title": "L1", "lesson": "l1"},
                          {"title": "Soon", "lesson": "soon", "level": "calc2"}]}])
    _write(tmp_path / "lessons" / "l1.json", {"blocks": lesson_blocks})
    for name, text in (extra_files or {}).items():
        _write(tmp_path / name, text)
    return ContentStore(tmp_path / "content", tmp_path / "lessons")


def test_broken_json_is_skipped_not_fatal(tmp_path):
    store = _small_store(tmp_path, [{"type": "topic", "id": "power"}],
                         extra_files={"content/broken.json": '[{"id": "x",}]'})
    assert "power" in store.topics_by_id             # the good file still loaded
    assert len(store.errors) == 1
    path, msg = store.errors[0]
    assert "broken.json" in path and "line 1" in msg


def test_unwritten_lesson_is_not_an_error(tmp_path):
    store = _small_store(tmp_path, [{"type": "topic", "id": "power"}])
    assert store.lesson_exists("l1") and not store.lesson_exists("soon")
    assert store.lesson("soon")["blocks"][0]["text"] == "Lesson coming soon."
    errors, notes = validate(store, graphs=[])
    assert errors == [] and any("soon" in n for n in notes)


def test_validator_catches_lesson_mistakes(tmp_path):
    store = _small_store(tmp_path, [
        {"type": "topic", "id": "no-such-topic"},
        {"type": "question", "prompt": "Pick", "choices": ["$1$", "$2$"], "answer": 5},
        {"type": "text", "text": r"Broken math: $\frac{1}$"},
        {"type": "mystery"},
    ])
    errors, _ = validate(store, graphs=[])
    joined = "\n".join(errors)
    assert "no-such-topic" in joined
    assert "answer 5" in joined
    assert "math doesn't parse" in joined
    assert "unknown block type 'mystery'" in joined


def test_validator_catches_bad_related_id(tmp_path):
    topics = [{"id": "a", "name": "A", "category": "c", "level": "calc1", "formula": "f",
               "related": ["ghost"]}]
    store = _small_store(tmp_path, [], topics=topics)
    errors, _ = validate(store, graphs=[])
    assert any("ghost" in e for e in errors)


def test_bad_tex_detection():
    assert _bad_tex(r"\int_0^1 x^2\,dx") is None
    assert _bad_tex(r"\frac{1}") is not None


def test_levels_inherit_and_default(tmp_path):
    store = _small_store(tmp_path, [])
    assert store.lesson_level == {"l1": "calc1", "soon": "calc2"}   # leaf overrides its group
    assert store.lesson_unit == {"l1": "Group", "soon": "Group"}
    errors, _ = validate(store, graphs=[])
    assert errors == []


def test_validator_requires_levels(tmp_path):
    topics = [{"id": "a", "name": "A", "category": "c", "formula": "f", "related": []},
              {"id": "b", "name": "B", "category": "c", "level": "calc3", "formula": "f"}]
    store = _small_store(tmp_path, [], topics=topics, group_level=None)
    assert store.topics_by_id["a"]["level"] == "calc1"           # defaulted, but flagged
    joined = "\n".join(validate(store, graphs=[])[0])
    assert "topic a (d.json): missing 'level'" in joined
    assert "level 'calc3'" in joined
    assert "'L1' has no level" in joined


def test_validator_checks_distractors(tmp_path):
    topics = [{"id": "a", "name": "A", "category": "c", "level": "calc1", "formula": "f",
               "latex": "x^2", "distractors": ["x^2", "x^3", "x^3", r"\frac{1}"]}]
    joined = "\n".join(validate(_small_store(tmp_path, [], topics=topics), graphs=[])[0])
    assert "same as the right answer" in joined
    assert "duplicate distractors" in joined
    assert "distractor doesn't parse" in joined


def test_validator_requires_distractors_on_quiz_cards(tmp_path):
    card = {"id": "power", "name": "Power Rule", "category": "derivatives", "level": "calc1",
            "formula": "d/dx x^n", "latex": r"x^n", "distractors": [r"x^{n+1}"]}
    exempt = dict(card, id="int-du", distractors=None)
    errors, _ = validate(_small_store(tmp_path, [], topics=[card, exempt]), graphs=[])
    assert errors == ["topic power (d.json): quiz card needs at least 3 distractors"]
