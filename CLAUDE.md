# Glitch - Project Instructions

## Overview

Photo management CLI with AI captioning (Ollama/vLLM) and face recognition (InsightFace).

## Key Files

- `glitch/config.py` - pydantic-settings config, reads `~/.config/glitch/config.toml`
- `glitch/cli.py` - Typer CLI entry point, also preloads CUDA libs via ctypes
- `glitch/caption.py` - OpenAI-compatible client for Ollama/vLLM vision models
- `glitch/faces.py` - InsightFace face detection/matching
- `glitch/db.py` - SQLite database with FTS5 search
- `schema.sql` - Database schema with triggers for FTS sync

## Architecture

```
User -> CLI (typer) -> Commands -> Services (caption, faces, db) -> SQLite + Ollama
```

- Config: pydantic-settings with TOML file + env vars
- LLM: OpenAI-compatible API (Ollama default, vLLM supported)
- Faces: InsightFace with CUDA, embeddings stored as BLOB
- Search: FTS5 with external content mode, triggers sync `captions.people_names`

## CUDA Setup

CUDA libraries are preloaded in `cli.py` via ctypes before InsightFace loads. This avoids needing `LD_LIBRARY_PATH` when running via `uv run glitch`.

## Database Notes

- FTS5 uses external content mode (`content=captions`)
- `captions.people_names` column synced by triggers when faces change
- Face embeddings are 512-dim float32 BLOBs from InsightFace

## Testing Changes

```bash
uv run glitch status                    # Check DB stats
uv run glitch add /path/to/photo.jpg    # Test full pipeline
uv run glitch search "query"            # Test FTS
uv run glitch search --person "Sean"    # Test person search
uv run glitch people                    # List known people
uv run glitch faces /path/to/photo.jpg  # Inspect face matches
```

## Common Issues

- **CUDA errors**: The ctypes preloading in cli.py handles this; if running Python directly, set LD_LIBRARY_PATH
- **NotFoundError from caption**: Ollama model not available, check `ollama list`
- **FTS5 T.people_names error**: Schema mismatch, ensure `captions.people_names` column exists
