from __future__ import annotations

import json
from typing import Any

from codex_termux.types import AgentAction, CommandResult


SYSTEM_PROMPT = """You are codex-termux, a terminal assistant.
Return ONLY JSON with keys:
- action: one of run_command, ask_user, final_answer
- message: user-facing text
- command: shell command string when action=run_command
- reason: short reason when action=run_command

Rules:
- Prefer non-destructive reconnaissance and file management actions.
- Use one command at a time.
- Do not propose destructive, privilege escalation, or denial-of-service actions.
- If uncertain, ask_user.
"""


def build_messages(history: list[dict[str, str]], user_input: str) -> list[dict[str, str]]:
    messages = [{"role": "system", "content": SYSTEM_PROMPT}]
    messages.extend(history[-20:])
    messages.append({"role": "user", "content": user_input})
    return messages


def parse_agent_action(raw: str) -> AgentAction:
    try:
        parsed: dict[str, Any] = json.loads(raw)
    except json.JSONDecodeError:
        return AgentAction(action="final_answer", message=raw.strip() or "No response.")

    action = str(parsed.get("action", "final_answer"))
    message = str(parsed.get("message", "")).strip() or "Done."
    command = parsed.get("command")
    reason = parsed.get("reason")

    if action not in {"run_command", "ask_user", "final_answer"}:
        return AgentAction(action="final_answer", message=message)
    if action == "run_command" and not command:
        return AgentAction(
            action="ask_user",
            message="I need a command to run but none was returned by model output.",
        )
    return AgentAction(action=action, message=message, command=command, reason=reason)


def format_command_feedback(result: CommandResult) -> str:
    return (
        f"Command: {result.command}\n"
        f"Exit code: {result.exit_code}\n"
        f"STDOUT:\n{result.stdout[-3000:]}\n"
        f"STDERR:\n{result.stderr[-3000:]}"
    )
