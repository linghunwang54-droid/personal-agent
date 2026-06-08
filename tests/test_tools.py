from __future__ import annotations

import json

from personal_agent import tools


def test_calculate_basic_arithmetic() -> None:
    assert tools.calculate("128 * 37 + 99") == "4835"


def test_calculate_rejects_unsafe_code() -> None:
    result = tools.calculate("__import__('os').system('echo bad')")
    assert "Could not calculate" in result


def test_add_and_list_todos(tmp_path, monkeypatch) -> None:
    todos_path = tmp_path / "todos.json"
    todos_path.write_text("[]\n", encoding="utf-8")
    monkeypatch.setattr(tools, "TODOS_PATH", todos_path)

    added = tools.add_todo("复习 tool calling", "周六")
    listed = tools.list_todos()

    assert "Added todo #1" in added
    assert "复习 tool calling" in listed
    assert json.loads(todos_path.read_text(encoding="utf-8"))[0]["due_date"] == "周六"


def test_search_notes(tmp_path, monkeypatch) -> None:
    notes_dir = tmp_path / "notes"
    notes_dir.mkdir()
    (notes_dir / "week1.md").write_text("# Week 1\n学习 Python 和 agent 工具调用。\n", encoding="utf-8")
    monkeypatch.setattr(tools, "NOTES_DIR", notes_dir)

    result = tools.search_notes("Python agent")

    assert "week1.md" in result
    assert "学习 Python" in result
