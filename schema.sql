-- Glitch Photo Management Database Schema

-- Main photo metadata table
CREATE TABLE IF NOT EXISTS photos (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    file_path TEXT UNIQUE NOT NULL,
    original_path TEXT,        -- Path before moving to organized/
    file_size INTEGER,
    date_taken TEXT,           -- From EXIF DateTimeOriginal (ISO 8601)
    date_modified TEXT,        -- File mtime (ISO 8601)
    date_added TEXT,           -- When added via glitch add (ISO 8601)
    date_processed TEXT,       -- When AI processed it (ISO 8601)
    processing_duration REAL,  -- Seconds taken to process
    user_context TEXT,         -- User-provided blurb ("Trip to Seattle")
    model_version TEXT         -- e.g., "qwen3-vl:30b"
);

CREATE INDEX IF NOT EXISTS idx_photos_date_taken ON photos(date_taken);
CREATE INDEX IF NOT EXISTS idx_photos_date_added ON photos(date_added);

-- AI-generated captions and metadata
CREATE TABLE IF NOT EXISTS captions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    photo_id INTEGER NOT NULL,
    caption TEXT NOT NULL,
    objects TEXT,              -- JSON array: ["mountain", "sunset", "people"]
    people_count INTEGER,
    location_hints TEXT,
    people_names TEXT,         -- Cached face names (space-separated) for FTS
    confidence_score REAL,     -- If model provides it
    FOREIGN KEY (photo_id) REFERENCES photos(id) ON DELETE CASCADE
);

CREATE INDEX IF NOT EXISTS idx_captions_photo_id ON captions(photo_id);

-- People (synced from Digikam or manually added)
CREATE TABLE IF NOT EXISTS people (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT UNIQUE NOT NULL,
    digikam_uuid TEXT,         -- UUID from Digikam's recognition.db
    digikam_tag_id INTEGER,    -- Tag ID from digikam4.db
    reference_photo_id INTEGER, -- Best reference photo for this person
    face_count INTEGER DEFAULT 0, -- Number of labeled faces
    FOREIGN KEY (reference_photo_id) REFERENCES photos(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_people_name ON people(name);

-- Face detections in photos
CREATE TABLE IF NOT EXISTS faces (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    photo_id INTEGER NOT NULL,
    person_id INTEGER,         -- NULL if unknown face
    bbox_x INTEGER,            -- Bounding box coordinates
    bbox_y INTEGER,
    bbox_w INTEGER,
    bbox_h INTEGER,
    embedding BLOB,            -- 512-dim face embedding from InsightFace
    confidence REAL,           -- Recognition confidence (0.0-1.0)
    from_digikam BOOLEAN DEFAULT 0, -- 1 if synced from Digikam
    cluster_id INTEGER,        -- For grouping unknown faces (Chinese Whispers)
    FOREIGN KEY (photo_id) REFERENCES photos(id) ON DELETE CASCADE,
    FOREIGN KEY (person_id) REFERENCES people(id) ON DELETE SET NULL
);

CREATE INDEX IF NOT EXISTS idx_faces_photo_id ON faces(photo_id);
CREATE INDEX IF NOT EXISTS idx_faces_person_id ON faces(person_id);
CREATE INDEX IF NOT EXISTS idx_faces_cluster_id ON faces(cluster_id);

-- FTS5 full-text search index (includes face names)
CREATE VIRTUAL TABLE IF NOT EXISTS captions_fts USING fts5(
    caption,
    objects,
    location_hints,
    people_names,              -- Face names for this photo
    content=captions,
    content_rowid=id
);

-- Triggers to keep FTS in sync (external content mode reads from captions table)
CREATE TRIGGER IF NOT EXISTS captions_ai AFTER INSERT ON captions BEGIN
    INSERT INTO captions_fts(rowid, caption, objects, location_hints, people_names)
    VALUES (new.id, new.caption, new.objects, new.location_hints, new.people_names);
END;

CREATE TRIGGER IF NOT EXISTS captions_ad AFTER DELETE ON captions BEGIN
    INSERT INTO captions_fts(captions_fts, rowid, caption, objects, location_hints, people_names)
    VALUES ('delete', old.id, old.caption, old.objects, old.location_hints, old.people_names);
END;

CREATE TRIGGER IF NOT EXISTS captions_au AFTER UPDATE ON captions BEGIN
    INSERT INTO captions_fts(captions_fts, rowid, caption, objects, location_hints, people_names)
    VALUES ('delete', old.id, old.caption, old.objects, old.location_hints, old.people_names);
    INSERT INTO captions_fts(rowid, caption, objects, location_hints, people_names)
    VALUES (new.id, new.caption, new.objects, new.location_hints, new.people_names);
END;

-- Trigger to update people_names in captions when faces are added
CREATE TRIGGER IF NOT EXISTS faces_ai AFTER INSERT ON faces BEGIN
    UPDATE captions SET people_names = (
        SELECT GROUP_CONCAT(p.name, ' ')
        FROM faces f
        JOIN people p ON f.person_id = p.id
        WHERE f.photo_id = new.photo_id
    )
    WHERE photo_id = new.photo_id;
END;

-- Trigger to update people_names in captions when faces are updated
CREATE TRIGGER IF NOT EXISTS faces_au AFTER UPDATE ON faces BEGIN
    UPDATE captions SET people_names = (
        SELECT GROUP_CONCAT(p.name, ' ')
        FROM faces f
        JOIN people p ON f.person_id = p.id
        WHERE f.photo_id = new.photo_id
    )
    WHERE photo_id = new.photo_id;
END;

-- Trigger to update people_names in captions when faces are deleted
CREATE TRIGGER IF NOT EXISTS faces_ad AFTER DELETE ON faces BEGIN
    UPDATE captions SET people_names = (
        SELECT GROUP_CONCAT(p.name, ' ')
        FROM faces f
        JOIN people p ON f.person_id = p.id
        WHERE f.photo_id = old.photo_id
    )
    WHERE photo_id = old.photo_id;
END;
