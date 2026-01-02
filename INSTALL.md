# Installation Guide for Glitch

## Project Structure

Glitch uses a **clean separation** between code and data:

```
~/sandbox/glitch/                    # Code repository
└── glitch/                          # Python package

/media/sean-gallagher/Experiment03/Photos/  # Photo data
├── glitch.db                        # Glitch database (created by glitch)
└── organized/                       # Organized photos
```

## Installation

### 1. Navigate to Code Directory

```bash
cd ~/sandbox/glitch
```

### 2. Create Virtual Environment

**Option A: Using uv (recommended, faster)**
```bash
uv venv
source .venv/bin/activate
uv pip install -e .
```

**Option B: Using standard Python venv**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -e .
```

### 3. Configure Photos Directory

Add to your `~/.bashrc` or `~/.zshrc`:

```bash
export GLITCH_PHOTOS_DIR="/media/sean-gallagher/Experiment03/Photos"
```

Then reload:
```bash
source ~/.bashrc  # or source ~/.zshrc
```

**Alternatively**, set it per-session:
```bash
export GLITCH_PHOTOS_DIR="/path/to/your/photos"
```

**Default**: If not set, glitch uses `/media/sean-gallagher/Experiment03/Photos`

### 4. Verify Installation

```bash
glitch --help
```

You should see:
```
Usage: glitch [OPTIONS] COMMAND [ARGS]...

  Incremental photo management with AI captioning and face recognition

Commands:
  add          Add new photos with optional context and date-based organization.
  recaption    Re-caption existing photos (if model improves).
  search       Search photos by caption, objects, people, etc.
  status       Show database statistics.
```

## First Steps

### 1. Initialize Database

```bash
glitch status
```

This creates `$GLITCH_PHOTOS_DIR/glitch.db` with the schema.

**Expected output:**
```
Glitch Database Status

Total photos                    0
Captioned photos                0
Total people                    0
Total faces                     0
  - From Digikam                0
  - Unknown faces               0
```

### 2. Add Photos (Requires vLLM)

**First, start vLLM in a separate terminal:**
```bash
vllm serve qwen3-vl:30b --host 0.0.0.0 --port 8000
```

**Then add photos:**
```bash
glitch add /path/to/photos --context "Test run"
```

**Or test with a single photo:**
```bash
glitch add test_subset/photo.jpg
```

### 3. Search Photos

```bash
glitch search "sunset"
glitch search "Sean Gallagher"
glitch search "hiking mountains"
```

## Directory Layout After Setup

```
~/sandbox/glitch/
├── .venv/                    # Virtual environment
├── glitch/                   # Source code
├── pyproject.toml
└── README.md

/media/sean-gallagher/Experiment03/Photos/
├── glitch.db                 # Glitch database (created)
├── Google Photos/            # Your photos
├── Moments/
├── organized/
└── ...
```

## Troubleshooting

### "No module named 'typer'"

Virtual environment not activated:
```bash
cd ~/sandbox/glitch
source .venv/bin/activate
```

### "vLLM connection error"

Make sure vLLM is running:
```bash
curl http://localhost:8000/v1/models
```

If not running, start it:
```bash
vllm serve qwen3-vl:30b --host 0.0.0.0 --port 8000
```

### GPU not available

InsightFace will fall back to CPU (slower but works). For best performance:
- Use a CUDA-capable GPU
- Install `onnxruntime-gpu` instead of `onnxruntime`

## Uninstall

```bash
# Remove virtual environment
cd ~/sandbox/glitch
rm -rf .venv

# Remove database (optional, keep if you want to preserve data)
# rm $GLITCH_PHOTOS_DIR/glitch.db

# Remove code (optional)
# rm -rf ~/sandbox/glitch
```

## Next Steps

See [README.md](README.md) for usage examples and [PLAN.md](PLAN.md) for architecture details.
