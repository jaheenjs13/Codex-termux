from __future__ import annotations

import unittest

from codex_termux.executor import run_command
from codex_termux.presets import build_preset


class PresetAndExecutorTests(unittest.TestCase):
    def test_recon_preset_contains_commands(self) -> None:
        plan = build_preset("recon", "example.com")
        self.assertGreaterEqual(len(plan.commands), 2)
        self.assertIn("socket.gethostbyname", plan.commands[0])

    def test_executor_runs_simple_command(self) -> None:
        result = run_command("echo hello")
        self.assertEqual(result.exit_code, 0)
        self.assertIn("hello", result.stdout)

    def test_executor_timeout(self) -> None:
        result = run_command("sleep 2", timeout_sec=1)
        self.assertEqual(result.exit_code, 124)
        self.assertTrue(result.timed_out)

    def test_recon_preset_url_target_uses_url_and_host(self) -> None:
        plan = build_preset("recon", "http://127.0.0.1:8080")
        self.assertTrue(any("curl -sSI http://127.0.0.1:8080" in c for c in plan.commands))
        self.assertTrue(any("127.0.0.1" in c for c in plan.commands))


if __name__ == "__main__":
    unittest.main()
