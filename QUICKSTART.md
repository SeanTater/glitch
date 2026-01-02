# Glitch Quick Start

## 🚀 Installation (1 minute)

```bash
cd ~/sandbox/glitch
uv venv && source .venv/bin/activate
uv pip install -e .
export GLITCH_PHOTOS_DIR="/media/sean-gallagher/Experiment03/Photos"
```

## ✅ Verify

```bash
glitch --help
glitch status
```

## 📊 Common Workflows

### First Time Setup

```bash
# Check stats
glitch status
```

### Daily Use

```bash
# Add new photos from camera (organized by date)
glitch add ~/Downloads/NewPhotos --context "Weekend trip"

# Search photos
glitch search "sunset mountain"
glitch search "photos with Sean"

# Check database stats
glitch status
```

## 🔧 Environment

```bash
# Add to ~/.bashrc
export GLITCH_PHOTOS_DIR="/media/sean-gallagher/Experiment03/Photos"

# Start vLLM (separate terminal, when GPU available)
vllm serve qwen3-vl:30b --host 0.0.0.0 --port 8000
```

## 📁 File Locations

- **Code**: `~/sandbox/glitch/`
- **Database**: `$GLITCH_PHOTOS_DIR/glitch.db`
- **Photos**: `$GLITCH_PHOTOS_DIR/`

## 🐛 Troubleshooting

| Problem | Solution |
|---------|----------|
| `No module named 'typer'` | `source .venv/bin/activate` |
| `vLLM connection error` | Start vLLM server first |
| GPU not found | Will fall back to CPU (slower) |

## 📖 Full Docs

- [INSTALL.md](INSTALL.md) - Detailed installation
- [README.md](README.md) - Full usage guide
- [PLAN.md](PLAN.md) - Architecture details
