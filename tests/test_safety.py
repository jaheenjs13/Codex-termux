from __future__ import annotations

import unittest

from codex_termux.config import SafetySettings
from codex_termux.safety import classify_command


class SafetyTests(unittest.TestCase):
    def test_allowlisted_command_autoruns(self) -> None:
        settings = SafetySettings(allowlist=["ls"], dangerous_patterns=["rm -rf /"])
        decision = classify_command("ls -la", settings, auto_run=True)
        self.assertEqual(decision.classification, "allowlisted")
        self.assertTrue(decision.auto_run)

    def test_dangerous_command_never_autoruns(self) -> None:
        settings = SafetySettings(allowlist=["ls"], dangerous_patterns=["rm -rf /"])
        decision = classify_command("rm -rf /tmp/foo", settings, auto_run=True)
        self.assertEqual(decision.classification, "dangerous")
        self.assertFalse(decision.auto_run)

    def test_unknown_command_requires_approval(self) -> None:
        settings = SafetySettings(allowlist=["ls"], dangerous_patterns=["rm -rf /"])
        decision = classify_command("touch a.txt", settings, auto_run=True)
        self.assertEqual(decision.classification, "safe_unknown")
        self.assertFalse(decision.auto_run)


if __name__ == "__main__":
    unittest.main()
