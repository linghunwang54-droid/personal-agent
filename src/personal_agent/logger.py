from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from .paths import EVENT_LOG_PATH, ensure_project_dirs


def log_event(event_type: str, payload: dict[str, Any]) -> None:
    ensure_project_dirs()
    event = {
        "timestamp": datetime.now(timezone.utc).isoformat(),
        "type": event_type,
        "payload": payload,
    }
    try:
        with EVENT_LOG_PATH.open("a", encoding="utf-8") as file:
            file.write(json.dumps(event, ensure_ascii=False) + "\n")
    except OSError:
        # Logging should never stop a beginner from running the agent.
        return
