"""Core media utilities for VideoOS."""

from core.media.project_loader import (
    get_project,
    get_raw_videos,
    load_project,
    save_project,
    validate_project,
)
from core.media.video import (
    classify_video_type,
    extract_audio,
    extract_frames,
    get_video_info,
    merge_videos,
)

__all__ = [
    "classify_video_type",
    "extract_audio",
    "extract_frames",
    "get_project",
    "get_raw_videos",
    "get_video_info",
    "load_project",
    "merge_videos",
    "save_project",
    "validate_project",
]
