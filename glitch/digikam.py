"""Digikam database integration."""

import sqlite3
import xml.etree.ElementTree as ET
from dataclasses import dataclass
from pathlib import Path

from .config import get_photos_dir


@dataclass
class LabeledFace:
    """A face with label and bounding box from Digikam."""

    image_path: Path
    person_name: str
    bbox: tuple[int, int, int, int]  # (x, y, width, height)


class DigikamReader:
    """Reader for Digikam database."""

    def __init__(self, digikam_db: Path | str):
        self.db_path = Path(digikam_db)
        self.conn = sqlite3.connect(str(self.db_path))
        self.conn.row_factory = sqlite3.Row

    def get_people(self) -> set[str]:
        """Get unique person names from Digikam."""
        cursor = self.conn.execute("""
            SELECT DISTINCT tp.value
            FROM TagProperties tp
            WHERE tp.property = 'person'
              AND tp.value != 'unknownPerson'
        """)
        return {row[0] for row in cursor.fetchall()}

    def get_labeled_faces(self) -> list[LabeledFace]:
        """Extract face labels + bounding boxes from Digikam.

        Returns list of LabeledFace objects with image paths, person names, and bounding boxes.
        """
        cursor = self.conn.execute("""
            SELECT
                i.name as image_name,
                ar.specificPath as root_path,
                a.relativePath as rel_path,
                itp.value as bbox_xml,
                t.name as person_name
            FROM ImageTagProperties itp
            JOIN Tags t ON itp.tagid = t.id
            JOIN Images i ON itp.imageid = i.id
            JOIN Albums a ON i.album = a.id
            JOIN AlbumRoots ar ON a.albumRoot = ar.id
            WHERE itp.property = 'tagRegion'
        """)

        results = []
        for row in cursor.fetchall():
            try:
                # Parse XML: <rect x="1401" y="2050" width="162" height="295"/>
                rect = ET.fromstring(row["bbox_xml"])
                bbox = (
                    int(rect.get("x", 0)),
                    int(rect.get("y", 0)),
                    int(rect.get("width", 0)),
                    int(rect.get("height", 0)),
                )

                # Construct full image path
                # Use GLITCH_PHOTOS_DIR as base, not the database's specificPath
                base_dir = get_photos_dir()

                # Strip leading '/' from relative path before joining
                rel_path = row["rel_path"] if row["rel_path"] else ""
                rel_path = rel_path.lstrip("/")

                image_path = base_dir / rel_path / row["image_name"]

                results.append(
                    LabeledFace(
                        image_path=image_path,
                        person_name=row["person_name"],
                        bbox=bbox,
                    )
                )
            except (ET.ParseError, ValueError) as e:
                # Skip invalid bounding boxes
                continue

        return results

    def close(self) -> None:
        """Close database connection."""
        if self.conn:
            self.conn.close()
