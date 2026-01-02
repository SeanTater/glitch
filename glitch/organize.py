"""File organization utilities."""

import shutil
from datetime import datetime
from pathlib import Path


def organize_photo(
    source_path: Path, date_taken: datetime | None, base_dir: Path | None = None
) -> Path:
    """Organize photo into date-based directory structure.

    Args:
        source_path: Current photo path
        date_taken: Date the photo was taken (from EXIF)
        base_dir: Base directory for organized photos (default: $GLITCH_PHOTOS_DIR/organized)

    Returns:
        New path after organization
    """
    if base_dir is None:
        from .config import get_photos_dir
        base_dir = get_photos_dir() / "organized"

    # Use date_taken if available, otherwise use file modification time
    if date_taken:
        date = date_taken
    else:
        stat = source_path.stat()
        date = datetime.fromtimestamp(stat.st_mtime)

    # Create directory structure: organized/YYYY/YYYY-MM-DD/
    year_dir = base_dir / str(date.year)
    date_dir = year_dir / date.strftime("%Y-%m-%d")
    date_dir.mkdir(parents=True, exist_ok=True)

    # Determine destination path
    dest_path = date_dir / source_path.name

    # Handle filename conflicts
    if dest_path.exists() and dest_path != source_path:
        # Add counter suffix
        stem = source_path.stem
        suffix = source_path.suffix
        counter = 1
        while dest_path.exists():
            dest_path = date_dir / f"{stem}_{counter}{suffix}"
            counter += 1

    # Move file if source and destination are different
    if source_path != dest_path:
        shutil.move(str(source_path), str(dest_path))

    return dest_path
