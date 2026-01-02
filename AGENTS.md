# Repository Guidelines

## Project Structure & Module Organization
The core package lives in `glitch/`, with the CLI entrypoint in `glitch/cli.py` and subcommands in `glitch/commands/`. Data models and DB access are in `glitch/models.py` and `glitch/db.py`. Configuration defaults live in `glitch/config.py`. The SQLite schema is defined in `schema.sql`. User data (photos and the `glitch.db` database) live outside the repo, typically under the photos directory configured via `GLITCH_PHOTOS_DIR` or `~/.config/glitch/config.toml`.

## Build, Test, and Development Commands
- `uv sync` installs dependencies from `pyproject.toml` and `uv.lock`.
- `uv venv && source .venv/bin/activate && uv pip install -e .` creates an editable dev install.
- `uv run glitch --help` runs the CLI without activating a venv.
- `glitch add /path/to/photos --context "Trip"` ingests and captions photos.
- `glitch search "sunset mountain"` queries the FTS database.
- `glitch search --person "Sean"` searches by matched person name.
- `glitch people` lists known people and face counts.
- `glitch faces /path/to/photo.jpg` inspects face matches for a photo.

## Coding Style & Naming Conventions
Python 3.10+ code, 4-space indentation, and PEP 8 conventions. Linting is configured via Ruff (`tool.ruff`) with a 100-character line length. Type checking is configured with mypy strict mode (`tool.mypy`). Keep module names short and descriptive; CLI command modules are named after their verb (e.g., `glitch/commands/search.py`).

## Testing Guidelines
There is no automated test suite in this repository yet. When adding tests, prefer `tests/` at the repo root with names like `test_*.py`, and document how to run them in this file.

## Commit & Pull Request Guidelines
The Git history is minimal and does not establish a commit message convention. Use clear, imperative subjects (e.g., “Add recaption workflow”). For PRs, include a concise description, any relevant CLI output, and note config or data directory changes (e.g., `GLITCH_PHOTOS_DIR`).

## Configuration & Data Safety
Configuration is read from `~/.config/glitch/config.toml` or environment variables like `GLITCH_LLM__MODEL`. The photos directory should be treated as persistent data; avoid repo changes that move or delete user photos without explicit confirmation.
