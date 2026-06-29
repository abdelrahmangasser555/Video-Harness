"""Pydantic models for VideoOS animation scenes (engine-agnostic project metadata)."""

from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field, model_validator

EngineName = Literal["remotion", "manim", "ai"]
SyncMode = Literal["speech", "fixed"]


class SceneTimeline(BaseModel):
    """When and how a scene sits on the edited video timeline."""

    start_at_seconds: float = Field(ge=0.0)
    playback_rate: float = Field(default=1.0, gt=0.0)
    sync_mode: SyncMode = "speech"


class SceneTransition(BaseModel):
    """How the backend compositor blends this scene in and out."""

    in_transition: str = Field(default="fade", alias="in")
    out_transition: str = Field(default="fade", alias="out")
    duration_seconds: float = Field(default=0.4, ge=0.0)

    model_config = {"populate_by_name": True}


class SceneRenderInfo(BaseModel):
    path: Path
    width: int = 1920
    height: int = 1080
    fps: int = 30
    checksum: str | None = None
    rendered_at: datetime | None = None

    model_config = {"arbitrary_types_allowed": True}


class ProjectSceneConfig(BaseModel):
    """Scene spec stored under projects/<name>/scenes/<id>/config.json."""

    id: str
    engine: EngineName
    source_path: Path
    timeline: SceneTimeline
    transition: SceneTransition = Field(default_factory=SceneTransition)
    props: dict[str, Any] = Field(default_factory=dict)
    render: SceneRenderInfo
    ai_provider: str | None = None

    model_config = {"arbitrary_types_allowed": True}

    @model_validator(mode="after")
    def validate_canonical_render_path(self) -> ProjectSceneConfig:
        normalized = str(self.render.path).replace("\\", "/")
        expected_suffix = f"scenes/{self.id}/render.mp4"
        if not normalized.endswith(expected_suffix):
            raise ValueError(
                f"scene render.path must end with {expected_suffix!r}, got {normalized!r}"
            )
        return self


class ProjectScenesIndex(BaseModel):
    version: int = 1
    scenes: list[str] = Field(default_factory=list)
