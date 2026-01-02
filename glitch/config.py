"""Configuration management for glitch using pydantic-settings."""

from functools import lru_cache
from pathlib import Path
from typing import Any

from pydantic import BaseModel
from pydantic_settings import BaseSettings, PydanticBaseSettingsSource, SettingsConfigDict

try:
    from pydantic_settings import TomlConfigSettingsSource
    TOML_AVAILABLE = True
except ImportError:
    TOML_AVAILABLE = False


CONFIG_FILE = Path.home() / ".config" / "glitch" / "config.toml"


class PathSettings(BaseModel):
    """Path-related settings."""

    photos_dir: Path = Path("/media/sean-gallagher/Experiment03/Photos")

    @property
    def db_path(self) -> Path:
        return self.photos_dir / "glitch.db"

    @property
    def digikam_db_path(self) -> Path:
        return self.photos_dir / "digikam4.db"


class LLMSettings(BaseModel):
    """LLM/captioning settings."""

    url: str = "http://localhost:11434/v1"
    model: str = "llava"
    temperature: float = 0.3


class FaceSettings(BaseModel):
    """Face recognition settings."""

    match_threshold: float = 0.6
    cluster_threshold: float = 0.6
    det_size: tuple[int, int] = (640, 640)
    ctx_id: int = 0  # GPU device ID
    crop_padding: float = 0.5  # Padding multiplier for Digikam face crops


class ProcessingSettings(BaseModel):
    """Processing/concurrency settings."""

    concurrency: int = 3  # Max concurrent LLM requests


class Settings(BaseSettings):
    """Main settings class with nested groups."""

    model_config = SettingsConfigDict(
        env_prefix="GLITCH_",
        env_nested_delimiter="__",
        extra="ignore",
    )

    paths: PathSettings = PathSettings()
    llm: LLMSettings = LLMSettings()
    faces: FaceSettings = FaceSettings()
    processing: ProcessingSettings = ProcessingSettings()

    @classmethod
    def settings_customise_sources(
        cls,
        settings_cls: type[BaseSettings],
        init_settings: PydanticBaseSettingsSource,
        env_settings: PydanticBaseSettingsSource,
        dotenv_settings: PydanticBaseSettingsSource,
        file_secret_settings: PydanticBaseSettingsSource,
    ) -> tuple[PydanticBaseSettingsSource, ...]:
        sources: list[PydanticBaseSettingsSource] = [init_settings, env_settings]
        if TOML_AVAILABLE and CONFIG_FILE.exists():
            sources.append(TomlConfigSettingsSource(settings_cls, CONFIG_FILE))
        return tuple(sources)


@lru_cache
def get_settings() -> Settings:
    """Get cached settings instance (singleton via lru_cache)."""
    return Settings()


# Backward compatibility - deprecated functions
def get_photos_dir() -> Path:
    """Deprecated: Use get_settings().paths.photos_dir instead."""
    return get_settings().paths.photos_dir


def get_db_path() -> Path:
    """Deprecated: Use get_settings().paths.db_path instead."""
    return get_settings().paths.db_path


def get_digikam_db_path() -> Path:
    """Deprecated: Use get_settings().paths.digikam_db_path instead."""
    return get_settings().paths.digikam_db_path
