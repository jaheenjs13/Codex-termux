from __future__ import annotations

import os
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import tomllib


CONFIG_PATH = Path.home() / ".config" / "codex-termux" / "config.toml"
OPENROUTER_SOURCE_NOTE = Path.cwd() / "openrouterapiandmodel.md"


DEFAULT_ALLOWLIST = [
    "ls",
    "pwd",
    "cd",
    "cat",
    "head",
    "tail",
    "grep",
    "sed",
    "awk",
    "find",
    "whoami",
    "id",
    "uname",
    "ps",
    "ss",
    "ip",
    "ping",
    "curl",
    "wget",
    "pkg",
    "apt",
    "python",
    "python3",
    "dig",
    "nmap -sV",
    "nmap -sT",
    "nmap -sn",
    "nikto -h",
]


DEFAULT_DANGEROUS_PATTERNS = [
    "rm -rf /",
    "mkfs",
    "dd if=",
    "chmod -R 777 /",
    "chown -R",
    ">:",
    "sudo",
    "su ",
    "reboot",
    "shutdown",
    "iptables -F",
    "masscan",
    "hydra",
    "sqlmap --os-shell",
    "metasploit",
]


@dataclass
class OpenRouterSettings:
    api_key: str = ""
    model: str = "arcee-ai/trinity-large-preview:free"
    api_url: str = "https://openrouter.ai/api/v1/chat/completions"


@dataclass
class AgentSettings:
    auto_run_allowlisted: bool = True
    max_tokens: int = 800
    temperature: float = 0.2


@dataclass
class SafetySettings:
    require_manual_for_dangerous: bool = True
    allowlist: list[str] = field(default_factory=lambda: list(DEFAULT_ALLOWLIST))
    dangerous_patterns: list[str] = field(
        default_factory=lambda: list(DEFAULT_DANGEROUS_PATTERNS)
    )


@dataclass
class StorageSettings:
    persist_history: bool = True
    persist_command_logs: bool = True
    base_dir: Path = Path.home() / ".local" / "share" / "codex-termux"


@dataclass
class RuntimeSettings:
    command_timeout_sec: int = 120
    max_output_chars: int = 8000


@dataclass
class AppConfig:
    openrouter: OpenRouterSettings = field(default_factory=OpenRouterSettings)
    agent: AgentSettings = field(default_factory=AgentSettings)
    safety: SafetySettings = field(default_factory=SafetySettings)
    storage: StorageSettings = field(default_factory=StorageSettings)
    runtime: RuntimeSettings = field(default_factory=RuntimeSettings)


def _read_toml(path: Path) -> dict[str, Any]:
    if not path.exists():
        return {}
    return tomllib.loads(path.read_text(encoding="utf-8"))


def _get_nested(config: dict[str, Any], section: str, key: str, default: Any) -> Any:
    return config.get(section, {}).get(key, default)


def _warn_if_plaintext_key_source() -> str | None:
    if not OPENROUTER_SOURCE_NOTE.exists():
        return None
    text = OPENROUTER_SOURCE_NOTE.read_text(encoding="utf-8", errors="ignore")
    if "sk-or-v1-" in text:
        return (
            "Warning: openrouterapiandmodel.md appears to contain a plaintext API key. "
            "Rotate it and move to OPENROUTER_API_KEY or config.toml."
        )
    return None


def _parse_source_note(
    path: Path = OPENROUTER_SOURCE_NOTE,
) -> tuple[str | None, str | None, str | None]:
    if not path.exists():
        return None, None, None
    text = path.read_text(encoding="utf-8", errors="ignore")
    key_match = re.search(r"(sk-or-v1-[A-Za-z0-9]+)", text)
    model_match = re.search(
        r"(?:ai model\s*:|model\s*=)\s*([^\n\r]+)", text, flags=re.IGNORECASE
    )
    base_url_match = re.search(r"base_url\s*=\s*([^\n\r]+)", text, flags=re.IGNORECASE)
    key = key_match.group(1).strip() if key_match else None
    model = model_match.group(1).strip() if model_match else None
    if model:
        model = model.strip("\"' ")
    base_url = base_url_match.group(1).strip() if base_url_match else None
    if base_url:
        base_url = base_url.strip("\"' ")
    return key, model, base_url


def _normalize_api_url(value: str) -> str:
    trimmed = value.rstrip("/")
    if trimmed.endswith("/chat/completions"):
        return trimmed
    if trimmed.endswith("/api/v1"):
        return f"{trimmed}/chat/completions"
    return trimmed


def load_config(path: Path = CONFIG_PATH) -> tuple[AppConfig, str | None]:
    raw = _read_toml(path)
    cfg = AppConfig()
    source_key, source_model, source_base_url = _parse_source_note()

    cfg.openrouter.model = _get_nested(raw, "openrouter", "model", cfg.openrouter.model)
    if source_model and "openrouter" not in raw:
        cfg.openrouter.model = source_model
    cfg.openrouter.api_url = _get_nested(
        raw, "openrouter", "api_url", cfg.openrouter.api_url
    )
    if source_base_url and "openrouter" not in raw:
        cfg.openrouter.api_url = source_base_url
    cfg.openrouter.api_url = _normalize_api_url(cfg.openrouter.api_url)
    cfg.openrouter.api_key = _get_nested(raw, "openrouter", "api_key", "")
    if not cfg.openrouter.api_key and source_key:
        cfg.openrouter.api_key = source_key
    cfg.openrouter.api_key = os.getenv("OPENROUTER_API_KEY", cfg.openrouter.api_key)

    cfg.agent.auto_run_allowlisted = bool(
        _get_nested(raw, "agent", "auto_run_allowlisted", cfg.agent.auto_run_allowlisted)
    )
    cfg.agent.max_tokens = int(_get_nested(raw, "agent", "max_tokens", cfg.agent.max_tokens))
    cfg.agent.temperature = float(
        _get_nested(raw, "agent", "temperature", cfg.agent.temperature)
    )

    cfg.safety.require_manual_for_dangerous = bool(
        _get_nested(
            raw,
            "safety",
            "require_manual_for_dangerous",
            cfg.safety.require_manual_for_dangerous,
        )
    )
    cfg.safety.allowlist = list(_get_nested(raw, "safety", "allowlist", cfg.safety.allowlist))
    cfg.safety.dangerous_patterns = list(
        _get_nested(raw, "safety", "dangerous_patterns", cfg.safety.dangerous_patterns)
    )

    cfg.storage.persist_history = bool(
        _get_nested(raw, "storage", "persist_history", cfg.storage.persist_history)
    )
    cfg.storage.persist_command_logs = bool(
        _get_nested(raw, "storage", "persist_command_logs", cfg.storage.persist_command_logs)
    )
    base_dir = _get_nested(raw, "storage", "base_dir", str(cfg.storage.base_dir))
    cfg.storage.base_dir = Path(base_dir).expanduser()
    cfg.runtime.command_timeout_sec = int(
        _get_nested(raw, "runtime", "command_timeout_sec", cfg.runtime.command_timeout_sec)
    )
    cfg.runtime.max_output_chars = int(
        _get_nested(raw, "runtime", "max_output_chars", cfg.runtime.max_output_chars)
    )

    return cfg, _warn_if_plaintext_key_source()


def init_config(path: Path = CONFIG_PATH) -> Path:
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        return path
    template = f"""[openrouter]
api_key = ""
model = "arcee-ai/trinity-large-preview:free"
api_url = "https://openrouter.ai/api/v1"

[agent]
auto_run_allowlisted = true
max_tokens = 800
temperature = 0.2

[safety]
require_manual_for_dangerous = true
allowlist = {DEFAULT_ALLOWLIST}
dangerous_patterns = {DEFAULT_DANGEROUS_PATTERNS}

[storage]
persist_history = true
persist_command_logs = true
base_dir = "{(Path.home() / ".local" / "share" / "codex-termux").as_posix()}"

[runtime]
command_timeout_sec = 120
max_output_chars = 8000
"""
    path.write_text(template, encoding="utf-8")
    return path
