"""Pydantic models for VideoOS core."""

from core.models.editing import (
    EditDecision,
    EditingConfig,
    EditingResult,
    FillerWord,
    PauseRegion,
)
from core.models.project import (
    AssemblyConfig,
    Branding,
    FolderInput,
    PathsInput,
    Project,
    ProjectConfig,
    ProjectValidationResult,
    TranscriptConfig,
    VideoClassification,
    VideoInfo,
)
from core.models.transcript import (
    ClipStructure,
    LanguageInfo,
    SceneSegment,
    SegmentTimestamp,
    Transcript,
    TranscriptSegment,
    VideoStructure,
    WordTimestamp,
)

__all__ = [
    "AssemblyConfig",
    "Branding",
    "ClipStructure",
    "EditDecision",
    "EditingConfig",
    "EditingResult",
    "FillerWord",
    "FolderInput",
    "LanguageInfo",
    "PathsInput",
    "PauseRegion",
    "Project",
    "ProjectConfig",
    "ProjectValidationResult",
    "TranscriptConfig",
    "SceneSegment",
    "SegmentTimestamp",
    "Transcript",
    "TranscriptSegment",
    "VideoClassification",
    "VideoInfo",
    "VideoStructure",
    "WordTimestamp",
]
