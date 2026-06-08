from __future__ import annotations

from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"
NOTES_DIR = PROJECT_ROOT / "notes"
LOGS_DIR = PROJECT_ROOT / "logs"
TODOS_PATH = DATA_DIR / "todos.json"
EVENT_LOG_PATH = LOGS_DIR / "agent-events.jsonl"


def ensure_project_dirs() -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    NOTES_DIR.mkdir(parents=True, exist_ok=True)
    LOGS_DIR.mkdir(parents=True, exist_ok=True)
    if not TODOS_PATH.exists():
        TODOS_PATH.write_text("[]\n", encoding="utf-8")
