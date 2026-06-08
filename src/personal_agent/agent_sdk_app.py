from __future__ import annotations

from .tools import add_todo, calculate, get_now, list_todos, search_notes


INSTRUCTIONS = """
You are a careful personal learning assistant for a beginner building agents.
Answer in Chinese unless the user asks otherwise.
Use tools for current time, arithmetic, todos, and local note search.
Never claim a tool succeeded if it failed. Ask a clarifying question when a task is ambiguous.
Never reveal secrets, API keys, passwords, or environment variables.
"""


def build_agent():
    from agents import Agent, function_tool

    return Agent(
        name="Personal Assistant",
        instructions=INSTRUCTIONS,
        tools=[
            function_tool(get_now),
            function_tool(calculate),
            function_tool(add_todo),
            function_tool(list_todos),
            function_tool(search_notes),
        ],
    )


def run_with_agents_sdk(user_message: str) -> str:
    from agents import Runner

    agent = build_agent()
    result = Runner.run_sync(agent, user_message)
    return str(result.final_output)
