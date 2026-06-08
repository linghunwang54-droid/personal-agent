from __future__ import annotations

import ast
import json
import math
import operator
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from .logger import log_event
from .paths import NOTES_DIR, TODOS_PATH, ensure_project_dirs


@dataclass
class Todo:
    id: int
    title: str
    due_date: str | None = None
    done: bool = False
    created_at: str = ""


def _read_todos() -> list[dict[str, Any]]:
    ensure_project_dirs()
    try:
        return json.loads(TODOS_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return []


def _write_todos(todos: list[dict[str, Any]]) -> None:
    ensure_project_dirs()
    TODOS_PATH.write_text(json.dumps(todos, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def get_now(timezone_name: str = "Asia/Shanghai") -> str:
    """Return the current time in the requested IANA timezone."""
    try:
        now = datetime.now(ZoneInfo(timezone_name))
    except ZoneInfoNotFoundError:
        return f"Unknown timezone: {timezone_name}. Try an IANA name like Asia/Shanghai."

    result = now.strftime("%Y-%m-%d %H:%M:%S %Z")
    log_event("tool_call", {"tool": "get_now", "timezone": timezone_name, "result": result})
    return result


_ALLOWED_BINARY_OPERATORS = {
    ast.Add: operator.add,
    ast.Sub: operator.sub,
    ast.Mult: operator.mul,
    ast.Div: operator.truediv,
    ast.FloorDiv: operator.floordiv,
    ast.Mod: operator.mod,
    ast.Pow: operator.pow,
}
_ALLOWED_UNARY_OPERATORS = {
    ast.UAdd: operator.pos,
    ast.USub: operator.neg,
}
_ALLOWED_FUNCTIONS = {
    "abs": abs,
    "round": round,
    "sqrt": math.sqrt,
}


def _eval_math_node(node: ast.AST) -> int | float:
    if isinstance(node, ast.Expression):
        return _eval_math_node(node.body)
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in _ALLOWED_BINARY_OPERATORS:
        left = _eval_math_node(node.left)
        right = _eval_math_node(node.right)
        return _ALLOWED_BINARY_OPERATORS[type(node.op)](left, right)
    if isinstance(node, ast.UnaryOp) and type(node.op) in _ALLOWED_UNARY_OPERATORS:
        return _ALLOWED_UNARY_OPERATORS[type(node.op)](_eval_math_node(node.operand))
    if isinstance(node, ast.Call) and isinstance(node.func, ast.Name) and node.func.id in _ALLOWED_FUNCTIONS:
        args = [_eval_math_node(arg) for arg in node.args]
        return _ALLOWED_FUNCTIONS[node.func.id](*args)
    raise ValueError("Only basic arithmetic is allowed.")


def calculate(expression: str) -> str:
    """Safely calculate a basic arithmetic expression."""
    try:
        tree = ast.parse(expression, mode="eval")
        result = _eval_math_node(tree)
    except Exception as exc:
        message = f"Could not calculate expression: {exc}"
        log_event("tool_error", {"tool": "calculate", "expression": expression, "error": str(exc)})
        return message

    log_event("tool_call", {"tool": "calculate", "expression": expression, "result": result})
    return str(result)


def add_todo(title: str, due_date: str | None = None) -> str:
    """Add a todo item to data/todos.json."""
    todos = _read_todos()
    next_id = max((int(todo.get("id", 0)) for todo in todos), default=0) + 1
    todo = Todo(
        id=next_id,
        title=title.strip(),
        due_date=due_date.strip() if due_date else None,
        created_at=datetime.now().isoformat(timespec="seconds"),
    )
    todos.append(asdict(todo))
    _write_todos(todos)

    result = f"Added todo #{todo.id}: {todo.title}"
    if todo.due_date:
        result += f" (due: {todo.due_date})"
    log_event("tool_call", {"tool": "add_todo", "arguments": asdict(todo), "result": result})
    return result


def list_todos() -> str:
    """List current todo items."""
    todos = _read_todos()
    if not todos:
        result = "No todos yet."
    else:
        lines = []
        for todo in todos:
            status = "done" if todo.get("done") else "open"
            due = f", due: {todo['due_date']}" if todo.get("due_date") else ""
            lines.append(f"#{todo['id']} [{status}] {todo['title']}{due}")
        result = "\n".join(lines)
    log_event("tool_call", {"tool": "list_todos", "result": result})
    return result


def search_notes(query: str) -> str:
    """Search Markdown and text files in notes/ using simple keyword matching."""
    ensure_project_dirs()
    query_terms = [term.lower() for term in query.split() if term.strip()]
    if not query_terms:
        return "Please provide a search query."

    matches: list[str] = []
    for note_path in sorted(_iter_note_files(NOTES_DIR)):
        text = note_path.read_text(encoding="utf-8", errors="ignore")
        lower_text = text.lower()
        score = sum(lower_text.count(term) for term in query_terms)
        if score == 0:
            continue
        snippet = _best_snippet(text, query_terms)
        matches.append(f"{note_path.name}: {snippet}")

    result = "\n".join(matches[:5]) if matches else "No matching notes found."
    log_event("tool_call", {"tool": "search_notes", "query": query, "result": result})
    return result


def _iter_note_files(notes_dir: Path) -> list[Path]:
    return [
        path
        for path in notes_dir.rglob("*")
        if path.is_file() and path.suffix.lower() in {".md", ".txt"}
    ]


def _best_snippet(text: str, query_terms: list[str]) -> str:
    lines = [line.strip() for line in text.splitlines() if line.strip()]
    for line in lines:
        lower_line = line.lower()
        if any(term in lower_line for term in query_terms):
            return line[:240]
    return (lines[0] if lines else text[:240])[:240]
