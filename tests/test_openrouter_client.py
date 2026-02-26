from __future__ import annotations

import unittest

from codex_termux.openrouter_client import OpenRouterClient


class OpenRouterClientTests(unittest.TestCase):
    def test_extract_content_prefers_content(self) -> None:
        msg = {"content": "hello", "reasoning": "hidden"}
        self.assertEqual(OpenRouterClient._extract_content(msg), "hello")

    def test_extract_content_falls_back_to_reasoning(self) -> None:
        msg = {"content": "", "reasoning": "fallback text"}
        self.assertEqual(OpenRouterClient._extract_content(msg), "fallback text")


if __name__ == "__main__":
    unittest.main()
