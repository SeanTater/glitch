# Glitch - Photo Management CLI

Incremental photo management with AI captioning and face recognition.

## Features

- **AI Captioning**: Generate searchable captions using Ollama or vLLM (vision models)
- **Face Recognition**: InsightFace-powered face detection and matching
- **Full-Text Search**: FTS5-powered search across captions, objects, locations, and people
- **Incremental Workflow**: Add photos as they arrive, not batch processing

## Quick Start

```bash
# Install
cd ~/sandbox/glitch
uv sync

# Add photos with captioning (files are organized by date)
uv run glitch add /path/to/photos --context "Weekend trip to Portland"

# Search
uv run glitch search "sunset mountain"
uv run glitch search "Sean Gallagher"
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

Environment variables also work: `GLITCH_LLM__MODEL=llava`, `GLITCH_PATHS__PHOTOS_DIR=/path/to/photos`

## Commands

| Command | Description |
|---------|-------------|
| `glitch add PATH` | Add photos with AI captioning, face detection, and date-based organization |
| `glitch search QUERY` | Search photos by caption, objects, people |
| `glitch organize` | Organize photos by date (no captioning) |
| `glitch status` | Show database statistics |

## Requirements

- Python 3.10+
- Ollama with a vision model (e.g., `ollama pull qwen3-vl:30b`)
- NVIDIA GPU recommended for face recognition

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
