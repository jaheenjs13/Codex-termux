from __future__ import annotations

import shlex

from codex_termux.config import SafetySettings
from codex_termux.types import SafetyDecision


def _first_token(command: str) -> str:
    try:
        parts = shlex.split(command)
    except ValueError:
        parts = command.split()
    return parts[0] if parts else ""


def classify_command(command: str, settings: SafetySettings, auto_run: bool) -> SafetyDecision:
    normalized = " ".join(command.strip().lower().split())

    for pattern in settings.dangerous_patterns:
        if pattern.lower() in normalized:
            return SafetyDecision(
                classification="dangerous",
                auto_run=False,
                reason=f"Matches dangerous pattern: {pattern}",
            )

    for allowed in settings.allowlist:
        allowed_norm = " ".join(allowed.strip().lower().split())
        if normalized == allowed_norm or normalized.startswith(f"{allowed_norm} "):
            return SafetyDecision(
                classification="allowlisted",
                auto_run=auto_run,
                reason=f"Command matched allowlist rule: {allowed}",
            )

    token = _first_token(normalized)
    if token in {"ls", "pwd", "cat", "find", "echo", "whoami", "id"}:
        return SafetyDecision(
            classification="safe_unknown",
            auto_run=False,
            reason="Read-like command, but not explicitly allowlisted.",
        )

    return SafetyDecision(
        classification="safe_unknown",
        auto_run=False,
        reason="Command is not in allowlist.",
    )
