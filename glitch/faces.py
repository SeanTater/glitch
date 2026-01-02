"""Face recognition using InsightFace."""

import cv2
import numpy as np
from insightface.app import FaceAnalysis
from pathlib import Path
from PIL import Image
from sklearn.metrics.pairwise import cosine_similarity

from .config import get_settings
from .models import Face


class FaceRecognizer:
    """Face recognition and matching using InsightFace."""

    def __init__(self):
        settings = get_settings().faces
        self.match_threshold = settings.match_threshold
        self.cluster_threshold = settings.cluster_threshold
        self.crop_padding = settings.crop_padding

        self.app = FaceAnalysis(
            providers=["CUDAExecutionProvider", "CPUExecutionProvider"]
        )
        self.app.prepare(ctx_id=settings.ctx_id, det_size=settings.det_size)

        # Load known people embeddings from database (name -> list of embeddings)
        self.known_people: dict[str, list[np.ndarray]] = {}
        self.person_names: dict[str, str] = {}

    def generate_embedding_from_crop(
        self, image_path: Path, bbox: tuple[int, int, int, int]
    ) -> np.ndarray | None:
        """Generate InsightFace embedding from a cropped face region (for Digikam faces).

        Args:
            image_path: Path to the full image
            bbox: Bounding box as (x, y, width, height) from Digikam

        Returns:
            512-dim embedding array, or None if no face detected
        """
        x, y, w, h = bbox

        # Load image and crop with padding (InsightFace needs context around face)
        try:
            img = Image.open(image_path)
            img_w, img_h = img.size

            # Add configurable padding around the bounding box
            pad_w, pad_h = int(w * self.crop_padding), int(h * self.crop_padding)
            x1 = max(0, x - pad_w)
            y1 = max(0, y - pad_h)
            x2 = min(img_w, x + w + pad_w)
            y2 = min(img_h, y + h + pad_h)

            cropped = img.crop((x1, y1, x2, y2))

            # Convert to cv2 format (BGR)
            cropped_cv = cv2.cvtColor(np.array(cropped), cv2.COLOR_RGB2BGR)

            # Run InsightFace on cropped region
            faces = self.app.get(cropped_cv)

            if len(faces) == 0:
                return None  # No face detected in crop

            # Return embedding of first (should be only) face
            return faces[0].embedding

        except (IOError, OSError):
            # Image file not found or can't be read
            return None

    def detect_faces(self, image_path: Path) -> list[Face]:
        """Detect faces and generate embeddings using InsightFace (for new photos).

        Args:
            image_path: Path to the image

        Returns:
            List of Face objects with embeddings and bounding boxes
        """
        try:
            img = cv2.imread(str(image_path))
            if img is None:
                return []

            faces = self.app.get(img)

            results = []
            for face in faces:
                bbox = face.bbox.astype(int)  # [x1, y1, x2, y2]
                embedding = face.embedding  # 512-dim vector

                # Match against known people
                person_id, confidence = self.match_face(embedding)

                results.append(
                    Face(
                        photo_id=0,  # Set by caller
                        person_id=person_id,
                        bbox=(
                            bbox[0],
                            bbox[1],
                            bbox[2] - bbox[0],
                            bbox[3] - bbox[1],
                        ),  # Convert to (x, y, w, h)
                        embedding=embedding,
                        confidence=confidence,
                    )
                )

            return results

        except (IOError, OSError):
            return []

    def match_face(
        self, embedding: np.ndarray, threshold: float | None = None
    ) -> tuple[int | None, float]:
        """Match face embedding against known people using cosine similarity.

        Args:
            embedding: 512-dim face embedding
            threshold: Minimum similarity score to consider a match (uses config default)

        Returns:
            Tuple of (person_id, confidence_score). Returns (None, best_score) if no match.
        """
        threshold = threshold if threshold is not None else self.match_threshold
        best_match, best_score = self.best_match(embedding)

        if best_match is None or best_score < threshold:
            return (None, best_score)

        # Return person_id (stored in known_people keys as string)
        # Note: Caller should convert person_name to person_id via database lookup
        return (best_match, best_score)

    def best_match(self, embedding: np.ndarray) -> tuple[int | None, float]:
        """Find best matching person for an embedding without applying a threshold."""
        best_match = None
        best_score = 0.0

        for person_id, known_embeddings in self.known_people.items():
            for known_emb in known_embeddings:
                similarity = cosine_similarity([embedding], [known_emb])[0][0]
                if similarity > best_score:
                    best_score = similarity
                    best_match = person_id

        return (best_match, best_score)

    def load_known_embeddings_from_db(self, db) -> None:
        """Load InsightFace embeddings from database (generated from labeled faces).

        Args:
            db: Database instance
        """
        conn = db.connect()
        cursor = conn.execute("""
            SELECT p.id, p.name, f.embedding
            FROM faces f
            JOIN people p ON f.person_id = p.id
            WHERE f.from_digikam = 1 AND f.embedding IS NOT NULL
        """)

        self.known_people.clear()
        self.person_names.clear()
        for row in cursor.fetchall():
            person_id = row["id"]
            embedding = np.frombuffer(row["embedding"], dtype=np.float32)

            # Store by person_id (as string) for matching
            if str(person_id) not in self.known_people:
                self.known_people[str(person_id)] = []
            self.known_people[str(person_id)].append(embedding)
            self.person_names[str(person_id)] = row["name"]

    def cluster_unknown_faces(
        self, face_embeddings: list[tuple[int, np.ndarray]]
    ) -> dict[int, int]:
        """Cluster unknown faces using Chinese Whispers algorithm.

        Args:
            face_embeddings: List of (face_id, embedding) tuples

        Returns:
            Dictionary mapping face_id to cluster_id
        """
        if len(face_embeddings) == 0:
            return {}

        # Build similarity graph
        from chinese_whispers import chinese_whispers, aggregate_clusters

        # Create edges with cosine similarity > threshold
        edges = []

        for i, (id1, emb1) in enumerate(face_embeddings):
            for j, (id2, emb2) in enumerate(face_embeddings[i + 1 :], start=i + 1):
                similarity = cosine_similarity([emb1], [emb2])[0][0]
                if similarity > self.cluster_threshold:
                    edges.append((str(id1), str(id2), similarity))

        # Run Chinese Whispers clustering
        clusters = chinese_whispers(edges, iterations=20)

        # Convert back to face_id -> cluster_id mapping
        result = {}
        for cluster_id, face_ids in enumerate(aggregate_clusters(clusters).values()):
            for face_id_str in face_ids:
                result[int(face_id_str)] = cluster_id

        return result
