"""Pydantic models for type-safe data structures."""

from datetime import datetime
from pathlib import Path

import numpy as np
from pydantic import BaseModel, Field, field_validator


class Photo(BaseModel):
    """Photo metadata model."""

    id: int | None = None
    file_path: str
    original_path: str | None = None
    file_size: int
    date_taken: datetime | None = None
    date_modified: datetime
    date_added: datetime = Field(default_factory=datetime.now)
    date_processed: datetime | None = None
    processing_duration: float | None = None
    user_context: str | None = None
    model_version: str | None = None

    model_config = {"arbitrary_types_allowed": True}


class Caption(BaseModel):
    """AI-generated caption and metadata."""

    id: int | None = None
    photo_id: int
    caption: str
    objects: list[str]
    people_count: int
    location_hints: str
    confidence_score: float | None = None

    @field_validator("objects", mode="before")
    @classmethod
    def parse_objects(cls, v: str | list[str]) -> list[str]:
        """Parse objects from JSON string or list."""
        if isinstance(v, str):
            import json

            return json.loads(v)
        return v


class Person(BaseModel):
    """Person model for face recognition."""

    id: int | None = None
    name: str
    digikam_uuid: str | None = None
    digikam_tag_id: int | None = None
    reference_photo_id: int | None = None
    face_count: int = 0


class Face(BaseModel):
    """Face detection model."""

    id: int | None = None
    photo_id: int
    person_id: int | None = None
    bbox: tuple[int, int, int, int]  # (x, y, w, h)
    embedding: np.ndarray | None = None  # 512-dim from InsightFace
    confidence: float
    from_digikam: bool = False
    cluster_id: int | None = None

    model_config = {"arbitrary_types_allowed": True}

    @field_validator("bbox", mode="before")
    @classmethod
    def parse_bbox(cls, v: tuple | list) -> tuple[int, int, int, int]:
        """Ensure bbox is a tuple."""
        if isinstance(v, list):
            return tuple(v)
        return v
