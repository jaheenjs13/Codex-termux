from __future__ import annotations

import os
import subprocess
import time

from codex_termux.types import CommandResult


def run_command(
    command: str,
    cwd: str | None = None,
    timeout_sec: int = 120,
) -> CommandResult:
    workdir = cwd or os.getcwd()
    start = time.monotonic()
    timed_out = False
    try:
        proc = subprocess.run(
            ["bash", "-lc", command],
            cwd=workdir,
            capture_output=True,
            text=True,
            check=False,
            timeout=timeout_sec,
        )
        exit_code = proc.returncode
        stdout = proc.stdout
        stderr = proc.stderr
    except subprocess.TimeoutExpired as exc:
        timed_out = True
        exit_code = 124
        stdout = exc.stdout or ""
        stderr = (exc.stderr or "") + f"\nCommand timed out after {timeout_sec}s."
    duration_ms = int((time.monotonic() - start) * 1000)
    return CommandResult(
        command=command,
        cwd=workdir,
        exit_code=exit_code,
        stdout=stdout,
        stderr=stderr,
        duration_ms=duration_ms,
        timed_out=timed_out,
    )
