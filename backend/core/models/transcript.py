"""Transcript and assembly metadata models."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field

from core.models.project import VideoClassification


class WordTimestamp(BaseModel):
    """Word-level timing entry."""

    word: str
    start: float
    end: float


class TranscriptSegment(BaseModel):
    """A single transcript segment with optional word timings."""

    id: int
    start: float
    end: float
    text: str
    words: list[WordTimestamp] = Field(default_factory=list)


class Transcript(BaseModel):
    """WhisperX transcription result for an assembled project video."""

    language: str
    language_probability: float | None = None
    segments: list[TranscriptSegment]
    words: list[WordTimestamp]
    source_video: Path
    duration: float
    mode: Literal["auto", "fixed", "mixed"] = "auto"
    configured_language: str = "auto"


class SegmentTimestamp(BaseModel):
    """Segment-level timestamp exported to ``timestamps.json``."""

    id: int
    start: float
    end: float
    text: str


class LanguageInfo(BaseModel):
    """Detected or configured transcription language."""

    language: str
    probability: float | None = None
    mode: Literal["auto", "fixed", "mixed"] = "auto"


class SceneSegment(BaseModel):
    """Logical section of the assembled canonical video."""

    id: str
    start: float
    end: float
    type: VideoClassification | Literal["silence", "clip_boundary", "unknown"]


class ClipStructure(BaseModel):
    """Source clip mapped onto the assembled timeline."""

    path: str
    start: float
    end: float
    type: VideoClassification


class VideoStructure(BaseModel):
    """High-level structure of the assembled canonical video."""

    layout: str
    duration: float
    resolution: str
    clips: list[ClipStructure] = Field(default_factory=list)
