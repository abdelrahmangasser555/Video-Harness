"""Editing pipeline models."""

from __future__ import annotations

from pathlib import Path
from typing import Literal

from pydantic import BaseModel, Field


class PauseRegion(BaseModel):
    """Silent interval detected in the assembled video."""

    start: float
    end: float

    @property
    def duration(self) -> float:
        return max(0.0, self.end - self.start)


class FillerWord(BaseModel):
    """Filler word detected from transcript timing."""

    word: str
    start: float
    end: float
    language: Literal["en", "ar", "unknown"] = "unknown"


class EditDecision(BaseModel):
    """Single removal decision applied during editing."""

    type: Literal["remove"] = "remove"
    start: float
    end: float
    reason: Literal["pause", "filler"]


class EditingConfig(BaseModel):
    """Conservative editing settings for Phase 3."""

    minimum_pause_duration: float = Field(default=1.2, gt=0)
    maximum_cut_duration: float = Field(default=5.0, gt=0)
    silence_threshold_db: float = -35.0
    intro_protected_seconds: float = Field(default=3.0, ge=0)
    outro_protected_seconds: float = Field(default=3.0, ge=0)
    filler_padding_seconds: float = Field(default=0.05, ge=0)


class EditingResult(BaseModel):
    """Outcome of the Phase 3 clean-video pipeline."""

    source_video: Path
    edited_video: Path
    original_duration: float
    final_duration: float
    decisions: list[EditDecision]
    removed_segments: list[EditDecision]
    pause_regions: list[PauseRegion] = Field(default_factory=list)
    filler_words: list[FillerWord] = Field(default_factory=list)
    silence_removed_seconds: float = 0.0
    filler_count: int = 0

    model_config = {"arbitrary_types_allowed": True}

    @property
    def removed_segment_count(self) -> int:
        return len(self.removed_segments)

    @property
    def duration_removed_seconds(self) -> float:
        return max(0.0, self.original_duration - self.final_duration)
