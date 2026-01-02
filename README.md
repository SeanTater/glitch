# Glitch - Photo Management CLI

Incremental photo management with AI captioning and face recognition.

## Features

- **AI Captioning**: Generate searchable captions using Ollama or vLLM vision models
- **Face Recognition**: InsightFace-powered face detection and matching
- **Full-Text Search**: FTS5 across captions, objects, locations, and people names
- **Incremental Workflow**: Add photos as they arrive, not batch processing

## Quick Start

```bash
cd ~/sandbox/glitch
uv sync

# Add photos with captioning (files are organized by date)
uv run glitch add /path/to/photos --context "Weekend trip to Portland"

# Search
uv run glitch search "sunset mountain"
uv run glitch search --person "Sean"
```

## Installation (Editable Dev)

```bash
cd ~/sandbox/glitch
uv venv && source .venv/bin/activate
uv pip install -e .
```

## Configuration

Config file: `~/.config/glitch/config.toml`

```toml
[paths]
photos_dir = "/media/sean-gallagher/Experiment03/Photos"

[llm]
url = "http://localhost:11434/v1"  # Ollama default
model = "qwen3-vl:30b"             # or llava, minicpm-v, etc.
temperature = 0.3

[faces]
match_threshold = 0.6
crop_padding = 0.5
ctx_id = 0  # GPU device

[processing]
concurrency = 3
```

Environment variables also work, e.g. `GLITCH_LLM__MODEL=llava`, `GLITCH_PATHS__PHOTOS_DIR=/path/to/photos`.

## Commands

| Command | Description |
|---------|-------------|
| `glitch add PATH` | Add photos with AI captioning, face detection, and date-based organization |
| `glitch search QUERY` | Search captions/objects/locations via FTS |
| `glitch search --person NAME` | Search photos by matched person name |
| `glitch people` | List known people and face counts |
| `glitch faces PATH` | Show detected faces for a photo |
| `glitch organize` | Organize photos by date (no captioning) |
| `glitch status` | Show database statistics |
| `glitch recaption [PATH]` | Re-caption photos if the model improves |

## Troubleshooting

- `No module named 'typer'`: activate the venv (`source .venv/bin/activate`) or use `uv run`.
- `vLLM connection error`: ensure the server is running, e.g. `vllm serve qwen3-vl:30b --host 0.0.0.0 --port 8000`.
- GPU not found: InsightFace falls back to CPU (slower).

## Project Structure

```
~/sandbox/glitch/          # Code
├── glitch/                # Python package
├── pyproject.toml         # Dependencies
└── schema.sql             # Database schema

~/.config/glitch/          # Config
└── config.toml            # Settings (optional)

/path/to/Photos/           # Data (separate from code)
├── glitch.db              # Glitch database (auto-created)
└── organized/             # Photos organized by date
```

## Requirements

- Python 3.10+
- Ollama with a vision model (e.g., `ollama pull qwen3-vl:30b`)
- NVIDIA GPU recommended for face recognition
