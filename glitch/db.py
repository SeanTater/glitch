"""Database operations for glitch."""

import json
import sqlite3
from datetime import datetime
from pathlib import Path

import numpy as np

from .models import Caption, Face, Person, Photo


class Database:
    """Database connection and operations."""

    def __init__(self, db_path: Path | str | None = None):
        if db_path is None:
            from .config import get_db_path
            self.db_path = get_db_path()
        else:
            self.db_path = Path(db_path)
        self.conn: sqlite3.Connection | None = None

    def connect(self) -> sqlite3.Connection:
        """Connect to the database."""
        if self.conn is None:
            self.conn = sqlite3.connect(str(self.db_path))
            self.conn.row_factory = sqlite3.Row
        return self.conn

    def initialize(self) -> None:
        """Initialize database schema."""
        schema_path = Path(__file__).parent.parent / "schema.sql"
        with open(schema_path) as f:
            schema = f.read()

        conn = self.connect()
        conn.executescript(schema)
        conn.commit()

    def close(self) -> None:
        """Close database connection."""
        if self.conn:
            self.conn.close()
            self.conn = None

    # Photo operations
    def insert_photo(self, photo: Photo) -> int:
        """Insert a photo and return its ID."""
        conn = self.connect()
        cursor = conn.execute(
            """
            INSERT INTO photos (
                file_path, original_path, file_size, date_taken, date_modified,
                date_added, date_processed, processing_duration, user_context, model_version
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                photo.file_path,
                photo.original_path,
                photo.file_size,
                photo.date_taken.isoformat() if photo.date_taken else None,
                photo.date_modified.isoformat(),
                photo.date_added.isoformat(),
                photo.date_processed.isoformat() if photo.date_processed else None,
                photo.processing_duration,
                photo.user_context,
                photo.model_version,
            ),
        )
        conn.commit()
        return cursor.lastrowid

    def get_or_create_photo(self, file_path: Path | str) -> int:
        """Get existing photo ID or create new photo entry."""
        conn = self.connect()
        cursor = conn.execute("SELECT id FROM photos WHERE file_path = ?", (str(file_path),))
        row = cursor.fetchone()

        if row:
            return row["id"]

        # Create minimal photo entry
        stat = Path(file_path).stat()
        photo = Photo(
            file_path=str(file_path),
            file_size=stat.st_size,
            date_modified=datetime.fromtimestamp(stat.st_mtime),
        )
        return self.insert_photo(photo)

    def get_photo(self, photo_id: int) -> Photo | None:
        """Get photo by ID."""
        conn = self.connect()
        cursor = conn.execute("SELECT * FROM photos WHERE id = ?", (photo_id,))
        row = cursor.fetchone()

        if not row:
            return None

        return Photo(
            id=row["id"],
            file_path=row["file_path"],
            original_path=row["original_path"],
            file_size=row["file_size"],
            date_taken=datetime.fromisoformat(row["date_taken"]) if row["date_taken"] else None,
            date_modified=datetime.fromisoformat(row["date_modified"]),
            date_added=datetime.fromisoformat(row["date_added"]),
            date_processed=datetime.fromisoformat(row["date_processed"]) if row["date_processed"] else None,
            processing_duration=row["processing_duration"],
            user_context=row["user_context"],
            model_version=row["model_version"],
        )

    # Caption operations
    def insert_caption(self, caption: Caption) -> int:
        """Insert a caption and return its ID."""
        conn = self.connect()
        cursor = conn.execute(
            """
            INSERT INTO captions (
                photo_id, caption, objects, people_count, location_hints, confidence_score
            ) VALUES (?, ?, ?, ?, ?, ?)
            """,
            (
                caption.photo_id,
                caption.caption,
                json.dumps(caption.objects),
                caption.people_count,
                caption.location_hints,
                caption.confidence_score,
            ),
        )
        conn.commit()
        return cursor.lastrowid

    # Person operations
    def insert_person(self, person: Person | str) -> int:
        """Insert a person and return their ID. Can accept Person model or name string."""
        if isinstance(person, str):
            person = Person(name=person)

        conn = self.connect()
        try:
            cursor = conn.execute(
                """
                INSERT INTO people (
                    name, digikam_uuid, digikam_tag_id, reference_photo_id, face_count
                ) VALUES (?, ?, ?, ?, ?)
                """,
                (
                    person.name,
                    person.digikam_uuid,
                    person.digikam_tag_id,
                    person.reference_photo_id,
                    person.face_count,
                ),
            )
            conn.commit()
            return cursor.lastrowid
        except sqlite3.IntegrityError:
            # Person already exists, return their ID
            cursor = conn.execute("SELECT id FROM people WHERE name = ?", (person.name,))
            return cursor.fetchone()["id"]

    def get_person_id(self, name: str) -> int | None:
        """Get person ID by name."""
        conn = self.connect()
        cursor = conn.execute("SELECT id FROM people WHERE name = ?", (name,))
        row = cursor.fetchone()
        return row["id"] if row else None

    def get_all_people(self) -> list[Person]:
        """Get all people."""
        conn = self.connect()
        cursor = conn.execute("SELECT * FROM people ORDER BY name")

        return [
            Person(
                id=row["id"],
                name=row["name"],
                digikam_uuid=row["digikam_uuid"],
                digikam_tag_id=row["digikam_tag_id"],
                reference_photo_id=row["reference_photo_id"],
                face_count=row["face_count"],
            )
            for row in cursor.fetchall()
        ]

    # Face operations
    def insert_face(self, face: Face) -> int:
        """Insert a face and return its ID."""
        conn = self.connect()

        # Convert embedding to blob
        embedding_blob = face.embedding.tobytes() if face.embedding is not None else None

        cursor = conn.execute(
            """
            INSERT INTO faces (
                photo_id, person_id, bbox_x, bbox_y, bbox_w, bbox_h,
                embedding, confidence, from_digikam, cluster_id
            ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                face.photo_id,
                face.person_id,
                face.bbox[0],
                face.bbox[1],
                face.bbox[2],
                face.bbox[3],
                embedding_blob,
                face.confidence,
                face.from_digikam,
                face.cluster_id,
            ),
        )
        conn.commit()
        return cursor.lastrowid

    def get_face_embeddings(self, person_id: int | None = None) -> list[tuple[int, np.ndarray]]:
        """Get face embeddings, optionally filtered by person_id.

        Returns list of (face_id, embedding) tuples.
        """
        conn = self.connect()

        if person_id is not None:
            cursor = conn.execute(
                "SELECT id, embedding FROM faces WHERE person_id = ? AND embedding IS NOT NULL",
                (person_id,),
            )
        else:
            cursor = conn.execute("SELECT id, embedding FROM faces WHERE embedding IS NOT NULL")

        results = []
        for row in cursor.fetchall():
            embedding = np.frombuffer(row["embedding"], dtype=np.float32)
            results.append((row["id"], embedding))

        return results

    # Search operations
    def search_captions(self, query: str, limit: int = 50) -> list[dict]:
        """Search captions using FTS5."""
        conn = self.connect()
        cursor = conn.execute(
            """
            SELECT
                p.id, p.file_path, p.date_taken,
                c.caption, c.objects, c.location_hints,
                GROUP_CONCAT(pe.name, ', ') as people
            FROM captions_fts cf
            JOIN captions c ON c.id = cf.rowid
            JOIN photos p ON p.id = c.photo_id
            LEFT JOIN faces f ON f.photo_id = p.id
            LEFT JOIN people pe ON pe.id = f.person_id
            WHERE captions_fts MATCH ?
            GROUP BY p.id
            ORDER BY rank
            LIMIT ?
            """,
            (query, limit),
        )

        results = []
        for row in cursor.fetchall():
            results.append({
                "id": row["id"],
                "file_path": row["file_path"],
                "date_taken": row["date_taken"],
                "caption": row["caption"],
                "objects": row["objects"],
                "location_hints": row["location_hints"],
                "people": row["people"],
            })

        return results

    # Statistics operations
    def get_stats(self) -> dict:
        """Get database statistics."""
        conn = self.connect()

        stats = {}
        stats["total_photos"] = conn.execute("SELECT COUNT(*) FROM photos").fetchone()[0]
        stats["captioned_photos"] = conn.execute(
            "SELECT COUNT(DISTINCT photo_id) FROM captions"
        ).fetchone()[0]
        stats["total_people"] = conn.execute("SELECT COUNT(*) FROM people").fetchone()[0]
        stats["total_faces"] = conn.execute("SELECT COUNT(*) FROM faces").fetchone()[0]
        stats["digikam_faces"] = conn.execute(
            "SELECT COUNT(*) FROM faces WHERE from_digikam = 1"
        ).fetchone()[0]
        stats["unknown_faces"] = conn.execute(
            "SELECT COUNT(*) FROM faces WHERE person_id IS NULL"
        ).fetchone()[0]

        return stats
