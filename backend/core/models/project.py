"""Project and media metadata models."""

from __future__ import annotations

from pathlib import Path
from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator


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


class ProjectConfig(BaseModel):
    """Declarative project specification stored in ``config.json``."""

    style: str
    branding: Branding
    orientation: Literal["vertical", "horizontal", "square"]
    fps: int = Field(gt=0)
    resolution: str
    input: InputConfig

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
