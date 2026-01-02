# Migration Summary: Code/Data Separation

## What Changed

### Before (Bad)
```
/media/sean-gallagher/Experiment03/Photos/
├── glitch/                # ❌ Code mixed with data
├── pyproject.toml         # ❌ Build config with photos
├── schema.sql             # ❌ Schema with photos
├── Google Photos/         # ✅ Data
└── Moments/               # ✅ Data
```

### After (Good)
```
~/sandbox/glitch/          # ✅ Code repository
├── glitch/                # Python package
├── pyproject.toml         # Dependencies
├── schema.sql             # Database schema
└── README.md              # Documentation

/media/.../Photos/         # ✅ Data directory
├── glitch.db              # Glitch database (created by glitch)
├── Google Photos/         # Your photos
└── organized/             # Organized photos
```

## Key Changes

### 1. New Configuration Module

**`glitch/config.py`** - Manages paths:
```python
def get_photos_dir() -> Path:
    """Get Photos directory from environment or default."""
    return Path(os.getenv("GLITCH_PHOTOS_DIR", 
                          "/media/sean-gallagher/Experiment03/Photos"))

def get_db_path() -> Path:
    """Database is always in Photos directory."""
    return get_photos_dir() / "glitch.db"
```

### 2. Environment Variable

Set `GLITCH_PHOTOS_DIR` to point to your data:
```bash
export GLITCH_PHOTOS_DIR="/media/sean-gallagher/Experiment03/Photos"
```

### 3. Database Location

- **Before**: `./glitch.db` (wherever you ran the command)
- **After**: `$GLITCH_PHOTOS_DIR/glitch.db` (always in Photos directory)

## Benefits

✅ **Version control friendly**: Only code in git, not photos  
✅ **Portable**: Install glitch anywhere, point to your Photos  
✅ **Clean**: No build artifacts in Photos directory  
✅ **Standard**: Follows Python package conventions  

## Installation

```bash
cd ~/sandbox/glitch
uv venv && source .venv/bin/activate
uv pip install -e .
export GLITCH_PHOTOS_DIR="/media/sean-gallagher/Experiment03/Photos"
glitch status
```

## Files Modified

- `glitch/config.py` - NEW: Configuration management
- `glitch/db.py` - Uses `get_db_path()` by default
- All documentation updated

## No Data Loss

All your existing files remain in `/media/sean-gallagher/Experiment03/Photos/`:
- All photo directories - Unchanged
- No `glitch.db` yet - Will be created on first run

## Next Steps

See [QUICKSTART.md](QUICKSTART.md) for installation and [INSTALL.md](INSTALL.md) for details.
