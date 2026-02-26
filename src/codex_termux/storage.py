from __future__ import annotations

import json
from dataclasses import asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from codex_termux.config import StorageSettings
from codex_termux.types import CommandResult, SafetyDecision


class StorageManager:
    def __init__(self, settings: StorageSettings) -> None:
        self.settings = settings
        self.base_dir = settings.base_dir
        self.session_id = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
        self.sessions_dir = self.base_dir / "sessions"
        self.commands_dir = self.base_dir / "commands"
        self.session_file = self.sessions_dir / f"{self.session_id}.jsonl"
        self.command_file = self.commands_dir / f"{self.session_id}.log"
        self._init_dirs()

    def _init_dirs(self) -> None:
        if self.settings.persist_history:
            self.sessions_dir.mkdir(parents=True, exist_ok=True)
        if self.settings.persist_command_logs:
            self.commands_dir.mkdir(parents=True, exist_ok=True)

    def log_message(self, role: str, content: str, extra: dict[str, Any] | None = None) -> None:
        if not self.settings.persist_history:
            return
        payload: dict[str, Any] = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "role": role,
            "content": content,
        }
        if extra:
            payload["extra"] = extra
        with self.session_file.open("a", encoding="utf-8") as fp:
            fp.write(json.dumps(payload, ensure_ascii=True) + "\n")

    def log_command(self, result: CommandResult, decision: SafetyDecision) -> None:
        if not self.settings.persist_command_logs:
            return
        payload = {
            "timestamp": datetime.now(timezone.utc).isoformat(),
            "decision": asdict(decision),
            "result": {
                "command": result.command,
                "cwd": result.cwd,
                "exit_code": result.exit_code,
                "duration_ms": result.duration_ms,
                "stdout_tail": result.stdout[-1000:],
                "stderr_tail": result.stderr[-1000:],
            },
        }
        with self.command_file.open("a", encoding="utf-8") as fp:
            fp.write(json.dumps(payload, ensure_ascii=True) + "\n")
