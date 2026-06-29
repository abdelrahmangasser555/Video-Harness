"""Canonical project artifacts and pipeline step definitions."""

from __future__ import annotations

from enum import Enum
from pathlib import Path

# Each project has exactly one file per role under out/. Never duplicate or version in-place.
ASSEMBLED_MP4 = "assembled.mp4"
EDITED_MP4 = "edited.mp4"
FINAL_MP4 = "final.mp4"

CANONICAL_VIDEO_ARTIFACTS = (ASSEMBLED_MP4, EDITED_MP4, FINAL_MP4)

# Each scene folder holds only config.json + render.mp4 (no caches, partials, or sidecars).
SCENE_CONFIG_FILE = "config.json"
SCENE_RENDER_FILE = "render.mp4"
SCENE_ALLOWED_FILES = frozenset({SCENE_CONFIG_FILE, SCENE_RENDER_FILE})


class PipelineStep(str, Enum):
    """The three production steps every standard project follows."""

    ASSEMBLY = "assembly"
    EDITING = "editing"
    FINAL = "final"


class ProjectMode(str, Enum):
    """How a project sources its base timeline."""

    STANDARD = "standard"
    """Raw footage → assembled.mp4 → edited.mp4 → final.mp4"""

    VOICEOVER = "voiceover"
    """No raw video. Voice track (e.g. out/voiceover.mp3) + scenes → final.mp4"""

    FULLY_ANIMATED = "fully_animated"
    """No assembled or edited base. Scenes only → final.mp4"""


def project_out_dir(project_dir: Path) -> Path:
    return project_dir / "out"


def canonical_path(project_dir: Path, filename: str) -> Path:
    """Return the single source-of-truth path for a canonical out/ artifact."""
    if filename not in CANONICAL_VIDEO_ARTIFACTS:
        raise ValueError(f"not a canonical artifact: {filename}")
    return project_out_dir(project_dir) / filename


def scene_dir(project_dir: Path, scene_id: str) -> Path:
    return project_dir / "scenes" / scene_id


def canonical_scene_render_path(project_dir: Path, scene_id: str) -> Path:
    """The only allowed rendered output for a scene."""
    return scene_dir(project_dir, scene_id) / SCENE_RENDER_FILE


def scene_scratch_dir(project_dir: Path, engine: str, scene_id: str) -> Path:
    """Temporary engine output — never kept inside scenes/<id>/."""
    return project_out_dir(project_dir) / ".engine_scratch" / engine / scene_id


def scene_cache_dir(project_dir: Path, scene_id: str) -> Path:
    """Fingerprints and render props — never kept inside scenes/<id>/."""
    return project_out_dir(project_dir) / ".scene_cache" / scene_id


def detect_project_mode(project_dir: Path) -> ProjectMode:
    """Infer project mode from available inputs."""
    raw_dir = project_dir / "raw"
    has_raw_video = raw_dir.is_dir() and any(
        raw_dir.glob(ext) for ext in ("*.mp4", "*.mov", "*.m4v", "*.webm", "*.mkv")
    )
    if has_raw_video:
        return ProjectMode.STANDARD

    out = project_out_dir(project_dir)
    has_voice = any(out.glob("voiceover.mp3")) or any(out.glob("voiceover.wav"))
    if has_voice:
        return ProjectMode.VOICEOVER

    return ProjectMode.FULLY_ANIMATED


def base_video_for_final(project_dir: Path) -> Path | None:
    """Video used when composing final.mp4. None for fully-animated projects."""
    mode = detect_project_mode(project_dir)
    if mode == ProjectMode.FULLY_ANIMATED:
        return None
    edited = canonical_path(project_dir, EDITED_MP4)
    if edited.is_file():
        return edited
    if mode == ProjectMode.STANDARD:
        assembled = canonical_path(project_dir, ASSEMBLED_MP4)
        if assembled.is_file():
            return assembled
    return None
