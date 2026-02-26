from __future__ import annotations

import unittest

from codex_termux.agent import parse_agent_action


class AgentTests(unittest.TestCase):
    def test_parse_run_command(self) -> None:
        raw = '{"action":"run_command","message":"running","command":"ls","reason":"inspect"}'
        action = parse_agent_action(raw)
        self.assertEqual(action.action, "run_command")
        self.assertEqual(action.command, "ls")

    def test_parse_invalid_json_falls_back(self) -> None:
        action = parse_agent_action("not json")
        self.assertEqual(action.action, "final_answer")

    def test_missing_command_downgrades_to_question(self) -> None:
        raw = '{"action":"run_command","message":"running"}'
        action = parse_agent_action(raw)
        self.assertEqual(action.action, "ask_user")


if __name__ == "__main__":
    unittest.main()
