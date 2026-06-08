from __future__ import annotations

import re

from .logger import log_event
from .tools import add_todo, calculate, get_now, list_todos, search_notes


SENSITIVE_PATTERNS = [
    "api key",
    "apikey",
    "openai_api_key",
    "secret",
    "password",
    "密钥",
    "密码",
]


def answer_locally(user_message: str) -> str:
    """A no-network practice mode that routes common requests to local tools."""
    normalized = user_message.strip().lower()
    log_event("user_message", {"message": user_message, "mode": "local"})

    if any(pattern in normalized for pattern in SENSITIVE_PATTERNS):
        answer = "我不能泄露或猜测 API Key、密码或密钥。你可以把它们放在本机环境变量里，并且不要提交到 Git。"
    elif _looks_like_time_request(normalized):
        timezone = "Asia/Shanghai" if ("上海" in user_message or "china" in normalized) else "Asia/Shanghai"
        answer = f"现在时间是：{get_now(timezone)}"
    elif _looks_like_calculation(normalized):
        expression = _extract_expression(user_message)
        answer = f"计算结果：{calculate(expression)}" if expression else "请给我一个更明确的算式。"
    elif _looks_like_add_todo(normalized):
        title, due_date = _extract_todo(user_message)
        if not title:
            answer = "请告诉我待办事项的具体内容。"
        else:
            answer = add_todo(title, due_date)
    elif "列出" in user_message and "待办" in user_message or "list todo" in normalized:
        answer = list_todos()
    elif "notes" in normalized or "笔记" in user_message or "总结" in user_message:
        query = user_message.replace("notes", "").replace("笔记", "").replace("总结", "").strip()
        answer = search_notes(query or "agent python 学习")
    elif len(user_message.strip()) < 4:
        answer = "这个任务有点模糊。你想让我聊天、添加待办、计算，还是搜索笔记？"
    else:
        answer = (
            "我现在在本地练习模式，可以帮你查时间、做简单计算、添加/列出待办、搜索 notes。"
            "配置 OPENAI_API_KEY 后可切换到 OpenAI Agents SDK 模式。"
        )

    log_event("assistant_message", {"message": answer, "mode": "local"})
    return answer


def _looks_like_time_request(text: str) -> bool:
    return any(keyword in text for keyword in ["几点", "现在", "time", "date"])


def _looks_like_calculation(text: str) -> bool:
    return "计算" in text or bool(re.search(r"\d+\s*[\+\-\*/]\s*\d+", text))


def _looks_like_add_todo(text: str) -> bool:
    return any(keyword in text for keyword in ["添加", "新增", "待办", "todo", "remind", "提醒"])


def _extract_expression(message: str) -> str:
    match = re.search(r"[\d\s\+\-\*/\.\(\)%]+", message)
    return match.group(0).strip() if match else ""


def _extract_todo(message: str) -> tuple[str, str | None]:
    cleaned = message.strip()
    for prefix in ["帮我添加一个待办", "添加一个待办", "新增待办", "帮我", "添加", "提醒我"]:
        cleaned = cleaned.replace(prefix, "")
    cleaned = cleaned.replace("：", ":").strip(" :，,。")

    due_match = re.search(r"(今天|明天|后天|周[一二三四五六日天]|星期[一二三四五六日天])[^，。,]*", cleaned)
    due_date = due_match.group(0) if due_match else None
    title = cleaned
    if due_date:
        title = cleaned.replace(due_date, "").strip(" ，,。:：")
    return title or cleaned, due_date
