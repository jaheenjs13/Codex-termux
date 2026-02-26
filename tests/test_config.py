from __future__ import annotations

import os
import tempfile
import unittest
from pathlib import Path

from codex_termux.config import _parse_source_note, _normalize_api_url, load_config


class ConfigTests(unittest.TestCase):
    def test_env_key_overrides_config_key(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            config_path = Path(tmp) / "config.toml"
            config_path.write_text(
                """
[openrouter]
api_key = "from_config"
model = "x/y"
""".strip(),
                encoding="utf-8",
            )
            os.environ["OPENROUTER_API_KEY"] = "from_env"
            cfg, _warning = load_config(config_path)
            self.assertEqual(cfg.openrouter.api_key, "from_env")
            del os.environ["OPENROUTER_API_KEY"]

    def test_defaults_when_missing_config(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            missing = Path(tmp) / "missing.toml"
            cfg, _warning = load_config(missing)
            self.assertTrue(cfg.agent.auto_run_allowlisted)
            self.assertTrue(cfg.safety.require_manual_for_dangerous)
            self.assertEqual(cfg.runtime.command_timeout_sec, 120)
            self.assertEqual(cfg.runtime.max_output_chars, 8000)

    def test_parse_source_note(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            note = Path(tmp) / "openrouterapiandmodel.md"
            note.write_text(
                """
api_key = sk-or-v1-abc123
base_url = https://openrouter.ai/api/v1
model = arcee-ai/trinity-large-preview:free
""".strip(),
                encoding="utf-8",
            )
            key, model, base_url = _parse_source_note(note)
            self.assertEqual(key, "sk-or-v1-abc123")
            self.assertEqual(model, "arcee-ai/trinity-large-preview:free")
            self.assertEqual(base_url, "https://openrouter.ai/api/v1")

    def test_normalize_api_url(self) -> None:
        self.assertEqual(
            _normalize_api_url("https://openrouter.ai/api/v1"),
            "https://openrouter.ai/api/v1/chat/completions",
        )
        self.assertEqual(
            _normalize_api_url("https://openrouter.ai/api/v1/chat/completions"),
            "https://openrouter.ai/api/v1/chat/completions",
        )


if __name__ == "__main__":
    unittest.main()
