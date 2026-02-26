# codex-termux

Codex-like custom CLI for Termux using OpenRouter and a free model.

## Features
- Interactive REPL agent (`codex-termux`)
- Single-shot natural language task mode (`codex-termux run "<task>"`)
- OpenRouter integration (Chat Completions API)
- Safe auto-run allowlist with manual confirmation for dangerous commands
- Session history and command execution logging
- Pentest-oriented presets: `recon`, `ports`, `web-enum`

## Safety model
- Allowlisted commands can auto-run.
- Unknown commands require approval.
- Dangerous patterns always require manual approval.

Use this only on systems you own or are explicitly authorized to test.

## Install (Termux)
```bash
pkg update -y
pkg install -y python
cd /path/to/this/repo
python -m pip install -e .
```

## Configure
Initialize config:
```bash
codex-termux config init
```

Set API key (recommended env var):
```bash
export OPENROUTER_API_KEY="your_key_here"
```

Optionally edit:
- `~/.config/codex-termux/config.toml`

Default model:
- `arcee-ai/trinity-large-preview:free`

## Usage
Interactive:
```bash
codex-termux
```

Single-shot:
```bash
codex-termux run "enumerate open ports on scanme.nmap.org safely"
```

Presets:
```bash
codex-termux preset recon example.com
codex-termux preset ports scanme.nmap.org
codex-termux preset web-enum https://example.com
```

Check local dependencies:
```bash
codex-termux doctor
```

Runtime tuning (in `config.toml`):
- `[runtime].command_timeout_sec` for long-running commands
- `[runtime].max_output_chars` to cap printed command output

## Local Practice Lab
Start a local vulnerable training target:
```bash
./scripts/start_local_lab.sh
```

Practice target:
- `http://127.0.0.1:8080`

Lab guide:
- `docs/local-lab.md`

## Development commands
Run tests:
```bash
python -m unittest discover -s tests
```
