from __future__ import annotations

from dataclasses import dataclass
from typing import Literal, Optional


ActionType = Literal["run_command", "ask_user", "final_answer"]
SafetyClass = Literal["allowlisted", "safe_unknown", "dangerous"]


@dataclass
class AgentAction:
    action: ActionType
    message: str
    command: Optional[str] = None
    reason: Optional[str] = None


@dataclass
class CommandResult:
    command: str
    cwd: str
    exit_code: int
    stdout: str
    stderr: str
    duration_ms: int
    timed_out: bool = False


@dataclass
class SafetyDecision:
    classification: SafetyClass
    auto_run: bool
    reason: str
