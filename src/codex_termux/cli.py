from __future__ import annotations

import argparse
import json
import os
import platform
import shutil
import sys

from codex_termux.agent import build_messages, parse_agent_action
from codex_termux.config import init_config, load_config
from codex_termux.executor import run_command
from codex_termux.openrouter_client import OpenRouterClient
from codex_termux.presets import build_preset
from codex_termux.safety import classify_command
from codex_termux.storage import StorageManager
from codex_termux.types import AgentAction, CommandResult, SafetyDecision


LEGAL_NOTICE = (
    "Use only on systems you own or are explicitly authorized to test. "
    "You are responsible for legal and policy compliance."
)


def _approval_prompt(command: str, reason: str) -> bool:
    print(f"[approval required] {command}")
    print(f"reason: {reason}")
    answer = input("Run this command? [y/N]: ").strip().lower()
    return answer in {"y", "yes"}


def _execute_with_safety(
    command: str,
    cfg_auto_run: bool,
    timeout_sec: int,
    safety_settings,
    storage: StorageManager,
) -> tuple[CommandResult | None, SafetyDecision]:
    decision = classify_command(command, safety_settings, cfg_auto_run)

    if decision.classification == "dangerous":
        should_run = _approval_prompt(command, decision.reason)
    elif decision.auto_run:
        should_run = True
    else:
        should_run = _approval_prompt(command, decision.reason)

    if not should_run:
        return None, decision

    result = run_command(command=command, cwd=os.getcwd(), timeout_sec=timeout_sec)
    storage.log_command(result, decision)
    return result, decision


def _render_command_feedback(result: CommandResult, max_output_chars: int) -> str:
    suffix = "\n[command timed out]" if result.timed_out else ""
    stdout = result.stdout[-max_output_chars:]
    stderr = result.stderr[-max_output_chars:]
    return (
        f"Command: {result.command}\n"
        f"Exit code: {result.exit_code}\n"
        f"Duration: {result.duration_ms} ms{suffix}\n"
        f"STDOUT:\n{stdout}\n"
        f"STDERR:\n{stderr}"
    )


def _single_turn_task(task: str) -> int:
    cfg, warning = load_config()
    if warning:
        print(warning, file=sys.stderr)

    storage = StorageManager(cfg.storage)
    client = OpenRouterClient(cfg.openrouter)
    history: list[dict[str, str]] = []
    storage.log_message("system", LEGAL_NOTICE)
    storage.log_message("user", task)

    messages = build_messages(history, task)
    model_output = client.chat(
        messages=messages,
        max_tokens=cfg.agent.max_tokens,
        temperature=cfg.agent.temperature,
    )
    action = parse_agent_action(model_output)
    storage.log_message("assistant", model_output)

    if action.action != "run_command":
        print(action.message)
        return 0

    result, _decision = _execute_with_safety(
        action.command or "",
        cfg.agent.auto_run_allowlisted,
        cfg.runtime.command_timeout_sec,
        cfg.safety,
        storage,
    )
    if result is None:
        print("Command canceled.")
        return 1

    feedback = _render_command_feedback(result, cfg.runtime.max_output_chars)
    print(feedback)
    return result.exit_code


def _run_repl() -> int:
    cfg, warning = load_config()
    if warning:
        print(warning, file=sys.stderr)

    print("codex-termux interactive mode")
    print(LEGAL_NOTICE)
    print("Type 'exit' to quit. Prefix with ! to run direct shell command.")

    storage = StorageManager(cfg.storage)
    client = OpenRouterClient(cfg.openrouter)
    history: list[dict[str, str]] = []

    while True:
        try:
            user_in = input(">>> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return 0

        if not user_in:
            continue
        if user_in.lower() in {"exit", "quit"}:
            return 0

        storage.log_message("user", user_in)

        if user_in.startswith("!"):
            command = user_in[1:].strip()
            result, decision = _execute_with_safety(
                command,
                cfg.agent.auto_run_allowlisted,
                cfg.runtime.command_timeout_sec,
                cfg.safety,
                storage,
            )
            if result is None:
                print("Command canceled.")
                storage.log_message(
                    "assistant",
                    "Command canceled by user",
                    extra={"command": command, "decision": decision.classification},
                )
            else:
                print(_render_command_feedback(result, cfg.runtime.max_output_chars))
                storage.log_message(
                    "assistant",
                    "Command executed",
                    extra={"command": command, "exit_code": result.exit_code},
                )
            continue

        user_prompt = user_in
        steps = 0
        while steps < 6:
            messages = build_messages(history, user_prompt)
            raw = client.chat(
                messages=messages,
                max_tokens=cfg.agent.max_tokens,
                temperature=cfg.agent.temperature,
            )
            action: AgentAction = parse_agent_action(raw)
            storage.log_message("assistant", raw)
            history.append({"role": "user", "content": user_prompt})
            history.append({"role": "assistant", "content": raw})

            if action.action in {"final_answer", "ask_user"}:
                print(action.message)
                break

            result, _decision = _execute_with_safety(
                action.command or "",
                cfg.agent.auto_run_allowlisted,
                cfg.runtime.command_timeout_sec,
                cfg.safety,
                storage,
            )
            if result is None:
                print("Command canceled.")
                break

            feedback = _render_command_feedback(result, cfg.runtime.max_output_chars)
            print(feedback)
            user_prompt = (
                "Use this command result to continue the task.\n" + feedback
            )
            steps += 1

        if steps >= 6:
            print("Stopped after max tool steps for this request.")


def _run_preset(name: str, target: str) -> int:
    cfg, warning = load_config()
    if warning:
        print(warning, file=sys.stderr)

    print(LEGAL_NOTICE)
    plan = build_preset(name, target)
    storage = StorageManager(cfg.storage)
    print(f"Preset '{plan.name}' for target '{plan.target}'")

    for command in plan.commands:
        result, _decision = _execute_with_safety(
            command,
            cfg.agent.auto_run_allowlisted,
            cfg.runtime.command_timeout_sec,
            cfg.safety,
            storage,
        )
        if result is None:
            print(f"Canceled: {command}")
            continue
        print(_render_command_feedback(result, cfg.runtime.max_output_chars))
    return 0


def _print_config() -> int:
    cfg, warning = load_config()
    if warning:
        print(warning, file=sys.stderr)
    safe_cfg = {
        "openrouter": {
            "api_key_set": bool(cfg.openrouter.api_key),
            "model": cfg.openrouter.model,
            "api_url": cfg.openrouter.api_url,
        },
        "agent": {
            "auto_run_allowlisted": cfg.agent.auto_run_allowlisted,
            "max_tokens": cfg.agent.max_tokens,
            "temperature": cfg.agent.temperature,
        },
        "safety": {
            "require_manual_for_dangerous": cfg.safety.require_manual_for_dangerous,
            "allowlist_count": len(cfg.safety.allowlist),
            "dangerous_patterns_count": len(cfg.safety.dangerous_patterns),
        },
        "storage": {
            "persist_history": cfg.storage.persist_history,
            "persist_command_logs": cfg.storage.persist_command_logs,
            "base_dir": cfg.storage.base_dir.as_posix(),
        },
        "runtime": {
            "command_timeout_sec": cfg.runtime.command_timeout_sec,
            "max_output_chars": cfg.runtime.max_output_chars,
        },
    }
    print(json.dumps(safe_cfg, indent=2))
    return 0


def _run_doctor() -> int:
    required = ["python", "curl", "bash"]
    recommended = ["nmap", "whatweb", "nikto"]
    termux_recommended_pkgs = ["python", "curl", "nmap", "git", "openssl", "jq"]
    prefix = os.environ.get("PREFIX", "")
    termux_detected = "com.termux" in prefix or bool(os.environ.get("TERMUX_VERSION"))
    print("codex-termux doctor")
    print(f"- platform: {platform.system()} {platform.release()}")
    print(f"- termux_detected: {'yes' if termux_detected else 'no'}")
    missing_required: list[str] = []

    for cmd in required:
        found = shutil.which(cmd)
        state = "OK" if found else "MISSING"
        print(f"- {cmd}: {state}")
        if not found:
            missing_required.append(cmd)

    for cmd in recommended:
        found = shutil.which(cmd)
        state = "OK" if found else "OPTIONAL_MISSING"
        print(f"- {cmd}: {state}")

    if missing_required:
        if termux_detected:
            print("Install required tools in Termux:")
            print("pkg update -y && pkg install -y python curl bash")
        else:
            print("Install required tools for your environment: python, curl, bash")
        return 1

    if termux_detected:
        print("Suggested Termux package baseline:")
        print("pkg update -y && pkg install -y " + " ".join(termux_recommended_pkgs))
    print("Minimum toolchain is ready.")
    return 0


def main() -> int:
    parser = argparse.ArgumentParser(prog="codex-termux")
    sub = parser.add_subparsers(dest="cmd")

    run_parser = sub.add_parser("run", help="Run one natural-language task")
    run_parser.add_argument("task", help="Task prompt")

    config_parser = sub.add_parser("config", help="Config operations")
    config_sub = config_parser.add_subparsers(dest="config_cmd")
    config_sub.add_parser("init", help="Create default config file")
    config_sub.add_parser("show", help="Print current config without secrets")

    preset_parser = sub.add_parser("preset", help="Run a pentest preset workflow")
    preset_parser.add_argument("name", choices=["recon", "ports", "web-enum"])
    preset_parser.add_argument("target")
    sub.add_parser("doctor", help="Check local tool availability for Termux")

    args = parser.parse_args()

    if args.cmd == "run":
        return _single_turn_task(args.task)
    if args.cmd == "config":
        if args.config_cmd == "init":
            path = init_config()
            print(f"Config initialized at {path}")
            return 0
        if args.config_cmd == "show":
            return _print_config()
        parser.error("Usage: codex-termux config [init|show]")
    if args.cmd == "preset":
        return _run_preset(args.name, args.target)
    if args.cmd == "doctor":
        return _run_doctor()
    return _run_repl()


if __name__ == "__main__":
    raise SystemExit(main())
