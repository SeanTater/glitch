"""EXIF metadata extraction."""

from datetime import datetime
from pathlib import Path

from PIL import Image
from PIL.ExifTags import TAGS


def extract_exif(image_path: Path) -> dict:
    """Extract EXIF metadata from an image.

    Args:
        image_path: Path to the image file

    Returns:
        Dictionary with extracted metadata including date_taken
    """
    try:
        img = Image.open(image_path)
        exif_data = img.getexif()

        metadata = {
            "date_taken": None,
            "camera_make": None,
            "camera_model": None,
            "gps_latitude": None,
            "gps_longitude": None,
        }

        if not exif_data:
            return metadata

        # Extract specific fields
        for tag_id, value in exif_data.items():
            tag_name = TAGS.get(tag_id, tag_id)

            if tag_name == "DateTimeOriginal":
                # Parse EXIF date format: "2024:01:15 14:30:00"
                try:
                    metadata["date_taken"] = datetime.strptime(
                        value, "%Y:%m:%d %H:%M:%S"
                    )
                except (ValueError, TypeError):
                    pass

            elif tag_name == "Make":
                metadata["camera_make"] = value

            elif tag_name == "Model":
                metadata["camera_model"] = value

            elif tag_name == "GPSInfo":
                # GPS data is more complex, extract if needed later
                pass

        return metadata

    except (IOError, OSError):
        # Image file can't be read
        return {
            "date_taken": None,
            "camera_make": None,
            "camera_model": None,
            "gps_latitude": None,
            "gps_longitude": None,
        }
