"""Pydantic models for Phase 4 composition utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Any, Literal

from pydantic import BaseModel, Field

PositionName = Literal[
    "top_left",
    "top_right",
    "bottom_left",
    "bottom_right",
    "center",
    "top_center",
    "bottom_center",
]

LayerType = Literal[
    "background",
    "video",
    "image",
    "text",
    "logo",
    "overlay",
    "animation",
    "captions",
    "effect",
]

TransitionName = Literal[
    "fade",
    "crossfade",
    "slide_up",
    "slide_down",
    "slide_left",
    "slide_right",
    "zoom",
    "blur",
    "wipe",
    "camera_switch",
]


class VideoSpec(BaseModel):
    """Target video encoding specification."""

    width: int = 1080
    height: int = 1920
    fps: int = 30

    model_config = {"frozen": True}


class Layer(BaseModel):
    """Single compositing layer in a scene stack."""

    id: str
    type: LayerType
    source: Path | None = None
    visible: bool = True
    opacity: float = Field(default=1.0, ge=0.0, le=1.0)
    position: PositionName = "center"
    scale: float = Field(default=1.0, gt=0.0)
    start_time: float = Field(default=0.0, ge=0.0)
    duration: float | None = None
    z_index: int = 0
    metadata: dict[str, Any] = Field(default_factory=dict)

    model_config = {"arbitrary_types_allowed": True}


class SceneComposition(BaseModel):
    """Declarative scene description for ``compose_scene``."""

    scene_id: str
    layers: list[Layer]
    duration: float | None = None
    spec: VideoSpec = Field(default_factory=VideoSpec)

    model_config = {"arbitrary_types_allowed": True}


class SceneSegment(BaseModel):
    """Scene clip with optional transition into the next scene."""

    scene_id: str
    video_path: Path
    transition: TransitionName | None = None
    transition_duration: float = 0.5

    model_config = {"arbitrary_types_allowed": True}


class ProjectComposition(BaseModel):
    """Full project composition request."""

    scenes: list[SceneSegment]
    background_music: Path | None = None
    music_volume: float = Field(default=0.25, ge=0.0, le=1.0)
    branding_logo: Path | None = None
    spec: VideoSpec = Field(default_factory=VideoSpec)

    model_config = {"arbitrary_types_allowed": True}


HookType = Literal[
    "punch_in",
    "crash_zoom",
    "punch_out",
    "slow_push",
    "double_punch",
    "shake",
    "whip_shake",
    "flash",
    "zoom_pulse",
]


class VideoHook(BaseModel):
    """Timed pattern-interrupt effect applied at a specific second in a clip."""

    hook_type: HookType
    at_seconds: float = Field(ge=0.0)
    duration: float = Field(default=0.35, gt=0.0)
    intensity: float = Field(
        default=1.35,
        gt=1.0,
        le=2.0,
        description="Peak zoom multiplier for zoom-style hooks.",
    )
    shake_strength: float = Field(default=28.0, gt=0.0)


class YoutubeLayoutConfig(BaseModel):
    """Timing and layout options for ``youtube_speaker_animation_layout``."""

    speaker_corner: PositionName = "top_right"
    speaker_pip_scale: float = Field(default=0.28, gt=0.0, le=1.0)
    animation_center_scale: float = Field(default=0.65, gt=0.0, le=1.0)
    solo_talk_seconds: float = Field(default=3.0, ge=0.0)
    animation_fade_in_seconds: float = Field(default=1.5, gt=0.0)
    reveal_hold_seconds: float = Field(
        default=5.0,
        ge=0.0,
        description="Seconds the animation stays visible while the speaker remains fullscreen.",
    )
    speaker_move_seconds: float = Field(default=2.0, gt=0.0)
    animation_enter_at: float | None = None
    speaker_move_at: float | None = None
    preserve_speaker_audio: bool = True
    background_color: str = "0x111827"
    margin: int = Field(default=40, ge=0)
    max_duration: float | None = None

    def animation_start(self) -> float:
        """Return when the center animation begins."""
        if self.animation_enter_at is not None:
            return self.animation_enter_at
        return self.solo_talk_seconds

    def speaker_move_start(self) -> float:
        """Return when the speaker begins moving to the pip corner."""
        if self.speaker_move_at is not None:
            return self.speaker_move_at
        return (
            self.animation_start()
            + self.animation_fade_in_seconds
            + self.reveal_hold_seconds
        )


class Phase4Report(BaseModel):
    """Integration test report for Phase 4 outputs."""

    tests_passed: bool
    generated_files: list[str]
    durations: dict[str, float]
    resolution: str
    fps: int
