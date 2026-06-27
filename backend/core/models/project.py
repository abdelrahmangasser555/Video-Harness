"""Project and media metadata models."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator

from core.models.editing import EditingConfig


class Branding(BaseModel):
    """Visual branding configuration for a project."""

    primary_color: str
    font: str


class FolderInput(BaseModel):
    """Load raw media from a project-relative folder."""

    mode: Literal["folder"] = "folder"
    path: str = "./raw"


class PathsInput(BaseModel):
    """Load raw media from explicit project-relative paths."""

    mode: Literal["paths"] = "paths"
    paths: list[str] = Field(min_length=1)


InputConfig = Annotated[FolderInput | PathsInput, Field(discriminator="mode")]

AssemblyLayout = Literal[
    "headshot",
    "screen_recording",
    "audio_only",
    "mixed",
    "picture_in_picture",
]


class AssemblyConfig(BaseModel):
    """Optional assembly layout for Phase 2 base video composition."""

    layout: AssemblyLayout = "mixed"
    primary_clip: str | None = None
    secondary_clip: str | None = None
    background_image: str | None = None
    clip_paths: list[str] = Field(default_factory=list)


TranscriptLanguage = Literal["auto", "ar", "en", "mixed"]


class TranscriptConfig(BaseModel):
    """Transcription language settings for Phase 2."""

    language: TranscriptLanguage = "mixed"
    primary_language: Literal["ar", "en"] | None = "ar"
    model: str | None = None
    accuracy: Literal["standard", "high"] = "high"
    hotwords: list[str] = Field(default_factory=list)
    mixed_chunk_seconds: float | None = Field(default=None, gt=0, le=30)


class TranscriptOptionsReference(BaseModel):
    """Documentation-only transcript option reference for project configs."""

    language: str = "auto | ar | en | mixed"
    primary_language: str = "ar | en"
    model: str = "tiny | base | small | medium | large-v2 | large-v3"
    accuracy: str = "standard | high"
    hotwords: str = "optional English/technical terms to preserve in mixed Arabic speech"
    mixed_chunk_seconds: str = "5-30, default 12 — smaller chunks detect language switches sooner"


class ProjectConfig(BaseModel):
    """Declarative project specification stored in ``config.json``."""

    style: str
    branding: Branding
    orientation: Literal["vertical", "horizontal", "square"]
    fps: int = Field(gt=0)
    resolution: str
    input: InputConfig
    assembly: AssemblyConfig | None = None
    transcript: TranscriptConfig | None = None
    transcript_options_reference: TranscriptOptionsReference | None = None
    editing: EditingConfig | None = None

    @field_validator("resolution")
    @classmethod
    def validate_resolution(cls, value: str) -> str:
        if "x" not in value:
            raise ValueError("resolution must be formatted as WIDTHxHEIGHT")
        width_text, height_text = value.lower().split("x", maxsplit=1)
        if not width_text.isdigit() or not height_text.isdigit():
            raise ValueError("resolution must contain numeric WIDTHxHEIGHT values")
        return value


class Project(BaseModel):
    """Loaded VideoOS project."""

    name: str
    root: Path
    config: ProjectConfig

    model_config = {"arbitrary_types_allowed": True}

    @property
    def config_path(self) -> Path:
        return self.root / "config.json"

    @property
    def raw_dir(self) -> Path:
        return self.root / "raw"

    @property
    def out_dir(self) -> Path:
        return self.root / "out"

    @property
    def scenes_dir(self) -> Path:
        return self.root / "scenes"

    @property
    def plan_json_path(self) -> Path:
        return self.root / "plan.json"

    @property
    def plan_md_path(self) -> Path:
        return self.root / "plan.md"

    def resolve_input_dir(self) -> Path:
        """Return the configured raw-media folder for folder input mode."""
        if not isinstance(self.config.input, FolderInput):
            raise ValueError("project input mode is not folder")
        input_path = Path(self.config.input.path)
        if input_path.is_absolute():
            return input_path
        return (self.root / input_path).resolve()


class ProjectValidationResult(BaseModel):
    """Summary of project layout validation."""

    project_root: Path
    created_directories: list[str] = Field(default_factory=list)
    created_files: list[str] = Field(default_factory=list)
    missing_required_files: list[str] = Field(default_factory=list)
    is_valid: bool


VideoClassification = Literal[
    "headshot",
    "screen_recording",
    "audio_only",
    "mixed",
    "presentation",
    "unknown",
]


class VideoInfo(BaseModel):
    """Metadata returned by ffprobe for a media file."""

    path: Path
    duration: float
    fps: float
    codec: str
    resolution: str
    width: int
    height: int
    audio_channels: int | None = None
    bitrate: int | None = None
    format: str
