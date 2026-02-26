# Repository Guidelines

## Project Structure & Module Organization
This repository is currently lightweight and contains a single top-level documentation file:
- `CONVERSATION_MEMORY.md`: session/context notes.

As the project grows, keep a predictable layout:
- `src/` for application code.
- `tests/` for automated tests.
- `docs/` for design notes and contributor documentation.
- `assets/` for static files (images, fixtures, sample data).

Prefer small, focused modules and mirror test paths to source paths (for example, `src/foo/bar.py` -> `tests/foo/test_bar.py`).

## Build, Test, and Development Commands
No build/test toolchain is configured yet in this repository.

When adding one, document commands in this file and in a project README. Typical examples:
- `make test`: run all tests.
- `make lint`: run static checks.
- `make format`: apply formatting.
- `make dev`: start local development workflow.

If `make` is not used, provide equivalent direct commands (for example, `pytest`, `npm test`, or `go test ./...`).

## Coding Style & Naming Conventions
Use these defaults unless a language-specific formatter is introduced:
- Indentation: 2 spaces for YAML/JSON/Markdown lists, 4 spaces for Python.
- Filenames: `snake_case` for code modules, `kebab-case` for docs/assets where appropriate.
- Keep functions small and names descriptive.
- Run formatter/linter before opening a PR.

If tooling is added (for example, `ruff`, `black`, `eslint`, `prettier`), treat tool output as authoritative.

## Testing Guidelines
There is no test framework configured yet. When adding tests:
- Place tests under `tests/`.
- Name tests clearly (`test_<behavior>`).
- Include at least one happy-path and one edge-case test per new feature.
- Add regression tests for bug fixes.

## Commit & Pull Request Guidelines
Git metadata is not available in this workspace, so no existing commit convention can be inferred.

Adopt Conventional Commits going forward:
- `feat: add parser for memory notes`
- `fix: handle empty conversation memory file`
- `docs: update contributor setup steps`

For pull requests, include:
- Clear summary of what changed and why.
- Linked issue/task (if applicable).
- Test evidence (command + result).
- Screenshots or sample output when behavior/output changes.
