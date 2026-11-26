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


def _small_store(tmp_path, lesson_blocks, topics=None, extra_files=None):
    topics = topics or [{"id": "power", "name": "Power Rule", "category": "derivatives",
                         "formula": "d/dx x^n = n x^(n-1)", "latex": r"x^n", "related": []}]
    _write(tmp_path / "content" / "d.json", topics)
    _write(tmp_path / "lessons" / "outline.json",
           [{"title": "Group", "children": [{"title": "L1", "lesson": "l1"},
                                            {"title": "Soon", "lesson": "soon"}]}])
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
    topics = [{"id": "a", "name": "A", "category": "c", "formula": "f", "related": ["ghost"]}]
    store = _small_store(tmp_path, [], topics=topics)
    errors, _ = validate(store, graphs=[])
    assert any("ghost" in e for e in errors)


def test_bad_tex_detection():
    assert _bad_tex(r"\int_0^1 x^2\,dx") is None
    assert _bad_tex(r"\frac{1}") is not None
