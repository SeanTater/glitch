# Glitch: Incremental Photo Management CLI - Implementation Plan

## Overview
Create **`glitch`**: a Python-based CLI tool for incremental photo management with AI captioning and face recognition.

**Why Python**: Heavy ML workload (vLLM + InsightFace) dominates. Rust adds complexity and multi-language bugs. **Pydantic + type hints + mypy** provide type safety through static analysis without Rust's overhead.

**Core Philosophy**: Incremental workflow, not batch processing. New photos arrive constantly, so the tool must handle `glitch add path/to/new/photos` seamlessly.

**Constraint**: vllm GPU unavailable for ~1 day (ML training run). Implementation/testing will wait until GPU is free.

**Architecture Decision**: Single language (Python) is simpler and less bug-prone than Rust + Python hybrid.

## Architecture Changes from Initial Plan

**Original**: Batch processor for one-time 126K photo captioning
**Updated**: Ongoing photo management system with:
- CLI subcommands (`add`, `search`, `recaption`, `status`)
- Incremental photo processing workflow
- Face recognition using qwen3-vl with reference photos from Digikam
- Physical file organization (move to `organized/YYYY/YYYY-MM-DD/`)
- User-provided context/blurbs when adding photos

## Requirements

### Core Functionality
- **Metadata to extract**: Caption, objects/scenes, people count, location hints, **face names**
- **Storage**: Separate SQLite database with FTS5 (won't interfere with Digikam)
- **API**: OpenAI-compatible at `http://localhost:8000/v1/chat/completions`, max 3 concurrent
- **Performance**: ~1-2 sec/image, JSON schema output (no reasoning tokens)

### Face Recognition (InsightFace)
- **Digikam integration**: Read face labels + bounding boxes from `digikam4.db`
- **61 labeled people**: Including "Sean Gallagher" (2,392 faces), "Gina Gallagher" (2,583 faces), etc.
- **Recognition method**: **InsightFace** (SOTA face detection + recognition)
  - Extract ~8,987 labeled face bounding boxes from Digikam's imagetagproperties table
  - Crop face regions and generate InsightFace embeddings (512-dim)
  - Store embeddings in our database (all in same InsightFace embedding space)
  - For new photos: detect faces, generate embeddings, match via cosine similarity
  - Much faster than asking qwen3-vl about each person (< 0.1 sec vs 1-2 sec)
- **Compute**: ~126K photos × 0.1 sec = 3.5 hours (vs 89-179 days with qwen3-vl approach!)
- **Goals**:
  1. Generate InsightFace embeddings for all Digikam-labeled faces (using bounding boxes)
  2. Detect faces in new photos using InsightFace
  3. Match against known people using cosine similarity on embeddings
  4. Cluster unknown faces using **Chinese Whispers** algorithm (parameter-free, linear time)
  5. Include face names in captions for searchability

**Key insights**:
- Digikam stores bounding boxes as XML in imagetagproperties table: `<rect x="1401" y="2050" width="162" height="295"/>`. We use these to crop faces and generate consistent InsightFace embeddings, rather than relying on Digikam's embeddings which may use a different model.
- **Chinese Whispers** chosen for clustering: Parameter-free graph-based algorithm, linear time complexity, widely used in modern face recognition systems. Avoids DBSCAN/HDBSCAN issues with high-dimensional embeddings.

### CLI Commands (Incremental Workflow)
```bash
# Add new photos with optional context
glitch add path/to/photos --context "Trip to Seattle, rainy weekend"

# Search for photos
glitch search "sunset mountain hiking"
glitch search "photos with Sean Gallagher"

# Re-caption existing photos (if model improves)
glitch recaption path/to/photos

# Stats and status
glitch status
```

## Architecture

### File Structure
```
/media/sean-gallagher/Experiment03/Photos/
├── pyproject.toml       # Python project config (dependencies, mypy, ruff)
├── glitch/
│   ├── __init__.py
│   ├── cli.py           # CLI entry point (argparse or typer)
│   ├── commands/
│   │   ├── __init__.py
│   │   ├── add.py       # glitch add - add new photos
│   │   ├── search.py    # glitch search - FTS5 search
│   │   ├── recaption.py # glitch recaption - re-process photos
│   │   └── status.py    # glitch status - show stats
│   ├── db.py            # Database operations (SQLite + Pydantic models)
│   ├── digikam.py       # Digikam database reader (recognition.db + digikam4.db)
│   ├── exif.py          # EXIF metadata extraction (piexif or Pillow)
│   ├── caption.py       # vllm API client (OpenAI SDK)
│   ├── faces.py         # Face recognition with InsightFace
│   ├── organize.py      # File moving to organized/YYYY/YYYY-MM-DD/
│   └── models.py        # Pydantic models for type safety
├── schema.sql           # Database schema
├── glitch.db            # Our SQLite database (photos, captions, faces)
├── digikam4.db          # Digikam's main database (read-only)
└── recognition.db       # Digikam's face recognition DB (read-only)
```

### Database Schema (`glitch.db`)

```sql
-- Main photo metadata table
CREATE TABLE photos (
    id INTEGER PRIMARY KEY,
    file_path TEXT UNIQUE NOT NULL,
    original_path TEXT,        -- Path before moving to organized/
    file_size INTEGER,
    date_taken TEXT,           -- From EXIF DateTimeOriginal
    date_modified TEXT,        -- File mtime
    date_added TEXT,           -- When added via glitch add
    date_processed TEXT,       -- When AI processed it
    processing_duration REAL,  -- Seconds taken to process
    user_context TEXT,         -- User-provided blurb ("Trip to Seattle")
    model_version TEXT         -- e.g., "qwen3-vl:30b"
);

-- AI-generated captions and metadata
CREATE TABLE captions (
    id INTEGER PRIMARY KEY,
    photo_id INTEGER NOT NULL,
    caption TEXT NOT NULL,
    objects TEXT,              -- JSON array: ["mountain", "sunset", "people"]
    people_count INTEGER,
    location_hints TEXT,
    confidence_score REAL,     -- If model provides it
    FOREIGN KEY (photo_id) REFERENCES photos(id)
);

-- People (synced from Digikam or manually added)
CREATE TABLE people (
    id INTEGER PRIMARY KEY,
    name TEXT UNIQUE NOT NULL,
    digikam_uuid TEXT,         -- UUID from Digikam's recognition.db
    digikam_tag_id INTEGER,    -- Tag ID from digikam4.db
    reference_photo_id INTEGER, -- Best reference photo for this person
    face_count INTEGER DEFAULT 0, -- Number of labeled faces
    FOREIGN KEY (reference_photo_id) REFERENCES photos(id)
);

-- Face detections in photos
CREATE TABLE faces (
    id INTEGER PRIMARY KEY,
    photo_id INTEGER NOT NULL,
    person_id INTEGER,         -- NULL if unknown face
    bbox_x INTEGER,            -- Bounding box coordinates
    bbox_y INTEGER,
    bbox_w INTEGER,
    bbox_h INTEGER,
    embedding BLOB,            -- 512-dim face embedding from InsightFace
    confidence REAL,           -- Recognition confidence (0.0-1.0)
    from_digikam BOOLEAN DEFAULT 0, -- 1 if synced from Digikam
    cluster_id INTEGER,        -- For grouping unknown faces (HDBSCAN/DBSCAN)
    FOREIGN KEY (photo_id) REFERENCES photos(id),
    FOREIGN KEY (person_id) REFERENCES people(id)
);

-- FTS5 full-text search index (includes face names)
CREATE VIRTUAL TABLE captions_fts USING fts5(
    caption,
    objects,
    location_hints,
    people_names,              -- Added for face search
    content=captions,
    content_rowid=id
);

-- Triggers to keep FTS in sync (people_names populated from faces table)
CREATE TRIGGER captions_ai AFTER INSERT ON captions BEGIN
    INSERT INTO captions_fts(rowid, caption, objects, location_hints, people_names)
    VALUES (
        new.id,
        new.caption,
        new.objects,
        new.location_hints,
        (SELECT GROUP_CONCAT(p.name, ' ')
         FROM faces f
         JOIN people p ON f.person_id = p.id
         WHERE f.photo_id = new.photo_id)
    );
END;

CREATE TRIGGER captions_ad AFTER DELETE ON captions BEGIN
    DELETE FROM captions_fts WHERE rowid = old.id;
END;

CREATE TRIGGER captions_au AFTER UPDATE ON captions BEGIN
    UPDATE captions_fts
    SET caption = new.caption,
        objects = new.objects,
        location_hints = new.location_hints
    WHERE rowid = new.id;
END;

-- Trigger to update FTS when faces are added
CREATE TRIGGER faces_ai AFTER INSERT ON faces BEGIN
    UPDATE captions_fts
    SET people_names = (
        SELECT GROUP_CONCAT(p.name, ' ')
        FROM faces f
        JOIN people p ON f.person_id = p.id
        WHERE f.photo_id = new.photo_id
    )
    WHERE rowid = (SELECT caption_id FROM captions WHERE photo_id = new.photo_id);
END;
```

**Key Design Notes:**
1. **people_names in FTS5**: Dynamically populated from faces table via trigger
2. **Reference photos**: Each person has 1 reference photo (highest quality from Digikam)
3. **Unknown faces**: person_id is NULL, can be grouped by cluster_id for later labeling
4. **Digikam sync**: from_digikam flag prevents re-processing existing labels

### Dependencies

**pyproject.toml**:
```toml
[project]
name = "glitch"
version = "0.1.0"
requires-python = ">=3.10"
dependencies = [
    # CLI
    "typer>=0.9.0",           # Modern CLI with type hints
    "rich>=13.0.0",           # Pretty terminal output + progress bars

    # Vision & Face Recognition
    "openai>=1.0.0",          # OpenAI-compatible API client for vLLM
    "insightface>=0.7.0",     # SOTA face detection + recognition
    "onnxruntime-gpu>=1.16.0", # ONNX runtime for InsightFace models

    # Database & Models
    "pydantic>=2.0.0",        # Type-safe data models + validation
    "sqlalchemy>=2.0.0",      # Database ORM (optional, or use sqlite3)

    # Image processing
    "pillow>=10.0.0",         # Image loading, EXIF extraction
    "piexif>=1.1.3",          # EXIF manipulation

    # ML utilities
    "numpy>=1.24.0",          # Array operations for embeddings
    "scikit-learn>=1.3.0",    # Cosine similarity
    "chinese-whispers>=0.8.0", # Parameter-free graph clustering for unknown faces

    # Async & HTTP
    "httpx>=0.25.0",          # Async HTTP client
    "tenacity>=8.2.0",        # Retry logic with exponential backoff
]

[tool.mypy]
strict = true
warn_return_any = true
warn_unused_configs = true

[tool.ruff]
line-length = 100
select = ["E", "F", "I", "UP", "B", "SIM"]
```

**Key packages**:
- `typer` - Modern CLI with type hints and auto-completion
- `insightface` - SOTA face detection + recognition (ArcFace model)
- `pydantic` - Runtime type validation + mypy static analysis
- `openai` - OpenAI-compatible API client for vLLM
- `rich` - Beautiful terminal output and progress bars
- `scikit-learn` - Cosine similarity for face matching, clustering for unknowns

## Implementation Steps

### Step 1: Project setup and CLI structure

```bash
cd /media/sean-gallagher/Experiment03/Photos
mkdir glitch
touch pyproject.toml
uv init  # or pip install -e .
```

**Main CLI router (`glitch/cli.py`)**:
```python
import typer
from rich.console import Console
from .commands import add, search, recaption, status

app = typer.Typer(help="Incremental photo management with AI captioning")
console = Console()


@app.command()
def add_photos(
    path: str = typer.Argument(..., help="Path to photos to add"),
    context: str | None = typer.Option(None, "--context", help="User-provided context/blurb"),
):
    """Add new photos with optional context."""
    add.run(path, context)


@app.command("search")
def search_photos(query: str = typer.Argument(..., help="Search query")):
    """Search photos by caption, objects, people, etc."""
    search.run(query)


@app.command()
def recaption(path: str | None = typer.Argument(None, help="Path to photos to re-caption")):
    """Re-caption existing photos (if model improves)."""
    recaption.run(path)


@app.command()
def status_cmd():
    """Show database statistics."""
    status.run()


if __name__ == "__main__":
    app()
```

### Step 2: Pydantic models (`glitch/models.py`)

```python
from pydantic import BaseModel, Field
from datetime import datetime
import numpy as np


class Photo(BaseModel):
    id: int | None = None
    file_path: str
    original_path: str | None = None
    file_size: int
    date_taken: datetime | None = None
    date_modified: datetime
    date_added: datetime = Field(default_factory=datetime.now)
    user_context: str | None = None


class Caption(BaseModel):
    photo_id: int
    caption: str
    objects: list[str]
    people_count: int
    location_hints: str


class Person(BaseModel):
    id: int | None = None
    name: str
    digikam_uuid: str | None = None
    face_count: int = 0


class Face(BaseModel):
    id: int | None = None
    photo_id: int
    person_id: int | None = None
    bbox: tuple[int, int, int, int]  # (x, y, w, h)
    embedding: np.ndarray  # 512-dim from InsightFace
    confidence: float
    from_digikam: bool = False
```

### Step 3: Digikam integration (`glitch/digikam.py`)

**Read Digikam face labels + bounding boxes** (NOT embeddings - we'll generate our own):

```python
import sqlite3
from pathlib import Path
import xml.etree.ElementTree as ET
from dataclasses import dataclass


@dataclass
class LabeledFace:
    image_path: Path
    person_name: str
    bbox: tuple[int, int, int, int]  # (x, y, width, height)


class DigikamReader:
    def __init__(self, digikam_db: Path):
        self.conn = sqlite3.connect(digikam_db)

    def get_labeled_faces(self) -> list[LabeledFace]:
        """Extract face labels + bounding boxes from Digikam."""
        cursor = self.conn.execute("""
            SELECT i.name, ar.specificPath, a.relativePath,
                   itp.property as bbox_xml, tp.value as person_name
            FROM ImageTagProperties itp
            JOIN TagProperties tp ON itp.tagid = tp.tagid
            JOIN Images i ON itp.imageid = i.id
            JOIN Albums a ON i.album = a.id
            JOIN AlbumRoots ar ON a.albumRoot = ar.id
            WHERE itp.property LIKE '<rect%'
              AND tp.property IN ('person', 'faceEngineId')
              AND tp.value != 'unknownPerson'
        """)

        results = []
        for img_name, root, rel_path, bbox_xml, person_name in cursor:
            # Parse XML: <rect x="1401" y="2050" width="162" height="295"/>
            rect = ET.fromstring(bbox_xml)
            bbox = (
                int(rect.get('x')),
                int(rect.get('y')),
                int(rect.get('width')),
                int(rect.get('height')),
            )

            image_path = Path(root) / rel_path / img_name
            results.append(LabeledFace(image_path, person_name, bbox))

        return results

    def get_people(self) -> set[str]:
        """Get unique person names from Digikam."""
        cursor = self.conn.execute("""
            SELECT DISTINCT tp.value
            FROM TagProperties tp
            WHERE tp.property = 'person'
              AND tp.value != 'unknownPerson'
        """)
        return {row[0] for row in cursor}
```

### Step 4: Face recognition with InsightFace (`glitch/faces.py`)

**Approach**:
1. For Digikam faces: Crop using bounding boxes, generate InsightFace embeddings
2. For new photos: Detect faces with InsightFace, match against our generated embeddings

```python
import insightface
from insightface.app import FaceAnalysis
import numpy as np
from sklearn.metrics.pairwise import cosine_similarity
from PIL import Image
import cv2


class FaceRecognizer:
    def __init__(self):
        self.app = FaceAnalysis(providers=['CUDAExecutionProvider', 'CPUExecutionProvider'])
        self.app.prepare(ctx_id=0, det_size=(640, 640))

        # Load known people embeddings from database (generated from Digikam faces)
        self.known_people: dict[str, list[np.ndarray]] = {}  # name -> list of embeddings

    def generate_embedding_from_crop(self, image_path: Path, bbox: tuple[int, int, int, int]) -> np.ndarray | None:
        """Generate InsightFace embedding from a cropped face region (for Digikam faces)."""
        # bbox is (x, y, width, height) from Digikam
        x, y, w, h = bbox

        # Load image and crop to bounding box
        img = Image.open(image_path)
        cropped = img.crop((x, y, x + w, y + h))

        # Convert to cv2 format
        cropped_cv = cv2.cvtColor(np.array(cropped), cv2.COLOR_RGB to BGR)

        # Run InsightFace on cropped region
        faces = self.app.get(cropped_cv)

        if len(faces) == 0:
            return None  # No face detected in crop (shouldn't happen with good Digikam data)

        # Return embedding of first (should be only) face
        return faces[0].embedding

    def detect_faces(self, image_path: Path) -> list[Face]:
        """Detect faces and generate embeddings using InsightFace (for new photos)."""
        img = cv2.imread(str(image_path))
        faces = self.app.get(img)

        results = []
        for face in faces:
            bbox = face.bbox.astype(int)  # [x1, y1, x2, y2]
            embedding = face.embedding  # 512-dim vector

            # Match against known people
            person_id, confidence = self.match_face(embedding)

            results.append(Face(
                photo_id=None,  # Set later
                person_id=person_id,
                bbox=(bbox[0], bbox[1], bbox[2] - bbox[0], bbox[3] - bbox[1]),
                embedding=embedding,
                confidence=confidence,
            ))

        return results

    def match_face(self, embedding: np.ndarray, threshold: float = 0.6) -> tuple[int | None, float]:
        """Match face embedding against known people using cosine similarity."""
        best_match = None
        best_score = threshold

        for person_name, known_embeddings in self.known_people.items():
            for known_emb in known_embeddings:
                similarity = cosine_similarity([embedding], [known_emb])[0][0]
                if similarity > best_score:
                    best_score = similarity
                    best_match = person_name

        return (best_match, best_score) if best_match else (None, 0.0)

    def load_known_embeddings_from_db(self, db_conn):
        """Load InsightFace embeddings from our database (generated from labeled faces)."""
        cursor = db_conn.execute("""
            SELECT p.name, f.embedding
            FROM faces f
            JOIN people p ON f.person_id = p.id
            WHERE f.from_digikam = 1 AND f.embedding IS NOT NULL
        """)

        for person_name, embedding_blob in cursor:
            embedding = np.frombuffer(embedding_blob, dtype=np.float32)
            if person_name not in self.known_people:
                self.known_people[person_name] = []
            self.known_people[person_name].append(embedding)
```

### Step 5: CLI command implementations

**`glitch add` (`glitch/commands/add.py`)**:
```python
from pathlib import Path
from rich.progress import Progress
import asyncio


async def run(path: str, context: str | None = None):
    """Add new photos with optional context."""
    photos = list(Path(path).rglob("*.jpg")) + list(Path(path).rglob("*.jpeg"))

    face_recognizer = FaceRecognizer()
    caption_client = CaptionClient("http://localhost:8000/v1")

    with Progress() as progress:
        task = progress.add_task(f"Processing {len(photos)} photos...", total=len(photos))

        # Process with max 3 concurrent (vLLM limit)
        semaphore = asyncio.Semaphore(3)

        async def process_photo(photo_path: Path):
            async with semaphore:
                # 1. Extract EXIF, organize by date
                metadata = extract_exif(photo_path)
                new_path = organize_photo(photo_path, metadata.date_taken)

                # 2. Caption with vLLM (include user context in prompt if provided)
                caption = await caption_client.caption(new_path, context)

                # 3. Detect faces with InsightFace (~0.1 sec)
                faces = face_recognizer.detect_faces(new_path)

                # 4. Store in database
                db.insert_photo(new_path, metadata, caption, faces, context)

                progress.advance(task)

        await asyncio.gather(*[process_photo(p) for p in photos])
```

**`glitch search` (`glitch/commands/search.py`)**:
- FTS5 query across captions, objects, locations, people names
- Support queries like "sunset", "Sean Gallagher", "hiking with friends"
- Use rich.Table to display results

**`glitch status`**: Show counts from database (total photos, captioned, faces, people)

### Step 6: Caption client (`glitch/caption.py`)

```python
from openai import AsyncOpenAI
import base64


class CaptionClient:
    def __init__(self, base_url: str):
        self.client = AsyncOpenAI(base_url=base_url, api_key="dummy")

    async def caption(self, image_path: Path, user_context: str | None = None) -> Caption:
        """Generate caption using vLLM."""
        with open(image_path, "rb") as f:
            img_base64 = base64.b64encode(f.read()).decode()

        context_prompt = f"Context: {user_context}\n\n" if user_context else ""
        prompt = f"""{context_prompt}Analyze this photo and provide:
1. A brief caption (1-2 sentences)
2. A list of objects and scenes visible
3. The number of people visible (0 if none)
4. Location hints based on visual clues

Respond in JSON format:
{{"caption": "...", "objects": [...], "people_count": 0, "location_hints": "..."}}"""

        response = await self.client.chat.completions.create(
            model="qwen3-vl:30b",
            messages=[
                {"role": "system", "content": "You are a photo analysis assistant."},
                {
                    "role": "user",
                    "content": [
                        {"type": "text", "text": prompt},
                        {"type": "image_url", "image_url": {"url": f"data:image/jpeg;base64,{img_base64}"}},
                    ],
                },
            ],
            temperature=0.3,
        )

        result = json.loads(response.choices[0].message.content)
        return Caption(**result)
```

## Testing Strategy

### Phase 1: Test add on small subset (when GPU available)
```bash
# Start vllm (user will do separately)
# vllm serve qwen3-vl:30b

python -m glitch add test_subset/ --context "Test run"

# Verify captioning + face recognition
sqlite3 glitch.db "SELECT p.file_path, c.caption,
  GROUP_CONCAT(pe.name) as faces,
  (SELECT COUNT(*) FROM faces WHERE photo_id = p.id) as face_count
FROM photos p
JOIN captions c ON p.id=c.photo_id
LEFT JOIN faces f ON p.id=f.photo_id
LEFT JOIN people pe ON f.person_id=pe.id
GROUP BY p.id
LIMIT 5;"
```

### Phase 2: Incremental real-world usage
```bash
# User gets new photos from camera
python -m glitch add ~/Downloads/NewPhotos --context "Weekend trip to Portland"

# Search for them
python -m glitch search "Portland"
python -m glitch search "photos with Gina"
python -m glitch search "sunset mountain"

# Check status
python -m glitch status
```

**Expected performance**:
- Face detection: ~0.1 sec/photo (InsightFace on GPU)
- Captioning: ~1-2 sec/photo (vLLM)
- **Total per photo**: ~1.1-2.1 sec (much better than 61-183 sec with qwen3-vl face matching!)
- **126K photos**: ~38-73 hours (vs 89-179 days with old approach)

## Files to Create

1. **pyproject.toml** - Python project config (dependencies, mypy, ruff)
2. **glitch/cli.py** - CLI entry point with typer (~80 lines)
3. **glitch/models.py** - Pydantic models for type safety (~80 lines)
4. **glitch/commands/*.py** - 5 command implementations (~400 lines total)
5. **glitch/db.py** - Database operations with Pydantic (~200 lines)
6. **glitch/digikam.py** - Digikam database reader (~150 lines)
7. **glitch/exif.py** - EXIF extraction with Pillow (~50 lines)
8. **glitch/caption.py** - vLLM API client (~100 lines)
9. **glitch/faces.py** - Face recognition with InsightFace (~150 lines)
10. **glitch/organize.py** - File moving to organized/ (~50 lines)
11. **schema.sql** - Database schema

**Total: ~1,260 lines** - Pythonic, type-safe (Pydantic + mypy), incremental photo management system

## Key Features Summary

✅ **Incremental workflow** - `glitch add` for ongoing use, not batch processing
✅ **Face recognition** - InsightFace (SOTA) generates embeddings from Digikam bounding boxes (0.1 sec/photo!)
✅ **Full-text search** - FTS5 across captions, objects, locations, people names
✅ **File organization** - Physical move to `organized/YYYY/YYYY-MM-DD/`
✅ **User context** - Provide blurbs when adding photos (included in vLLM prompt)
✅ **Type safety** - Pydantic models + mypy strict mode
✅ **Resumable** - Track processed files in database, survive interruptions
✅ **Digikam compatible** - Extract 8,987 labeled face bounding boxes, generate InsightFace embeddings, don't interfere with Digikam
✅ **Single language** - Python for everything (ML-heavy workload, simpler than Rust+Python)

## Architecture Decisions Made

✅ **Python over Rust**: ML-dominant workload, avoid multi-language complexity
✅ **InsightFace over qwen3-vl face matching**: 2,700x faster (0.1 sec vs 183 sec per photo!)
✅ **Generate InsightFace embeddings from Digikam bounding boxes**: Extract 8,987 labeled face regions from Digikam, crop and generate InsightFace embeddings. This ensures all embeddings (Digikam-labeled + new photos) are in the same embedding space for accurate matching.
✅ **Cosine similarity on embeddings**: Match new faces against our generated InsightFace embeddings using cosine similarity
✅ **Chinese Whispers clustering**: Parameter-free graph-based algorithm for unknown faces. Linear time complexity, no parameter tuning required, avoids DBSCAN/HDBSCAN issues with 512-dim embeddings.
✅ **Bounding boxes stored**: Enable face cropping, detailed search later ("close-up of Sean")

## Future Enhancements

1. **Face clustering UI**: Show grouped unknown faces for user labeling
2. **Video support**: Extract keyframes from MP4/MOV, caption + detect faces
3. **Semantic duplicate detection**: Use caption embeddings to find similar photos
4. **Album summarization**: Generate descriptions for Google Photos albums
5. **Face search refinement**: "close-up of X", "X smiling", etc. using bounding boxes
6. **Export**: Generate markdown reports, photo books, timelines
