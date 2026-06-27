"""Central test and runner configuration.

Change variables here to control all phase tests and pipeline runners.
"""

from __future__ import annotations

import os
from pathlib import Path

from core.models.editing import EditingConfig
from core.models.project import Project
from core.media.project_loader import get_project
from core.paths import find_repo_root

# ---------------------------------------------------------------------------
# Project
# ---------------------------------------------------------------------------
PROJECT_NAME = "project_test_001"

# ---------------------------------------------------------------------------
# Phase 1
# ---------------------------------------------------------------------------
FRAME_EXTRACT_INTERVAL_SECONDS = 2.0

# ---------------------------------------------------------------------------
# Phase 2
# ---------------------------------------------------------------------------
WHISPER_MODEL = os.environ.get("VIDEOOS_WHISPER_MODEL", "tiny")
TRANSCRIPT_LANGUAGE = None  # None = use project config; or "mixed", "ar", "en", "auto"

# ---------------------------------------------------------------------------
# Phase 3 — tuned so the test project actually removes dead air between clips
# ---------------------------------------------------------------------------
EDITING_MINIMUM_PAUSE_DURATION = 0.9
EDITING_MAXIMUM_CUT_DURATION = 12.0
EDITING_SILENCE_THRESHOLD_DB = -30.0
EDITING_INTRO_PROTECTED_SECONDS = 1.0
EDITING_OUTRO_PROTECTED_SECONDS = 1.0
EDITING_FILLER_PADDING_SECONDS = 0.05

MIN_EXPECTED_REMOVED_SEGMENTS = 1
MIN_EXPECTED_DURATION_REMOVED_SECONDS = 2.0

# ---------------------------------------------------------------------------
# Sample config written when a project config.json is empty
# ---------------------------------------------------------------------------
SAMPLE_PROJECT_CONFIG = {
    "style": "tech",
    "branding": {
        "primary_color": "#2563eb",
        "font": "Inter",
    },
    "orientation": "vertical",
    "fps": 30,
    "resolution": "1080x1920",
    "input": {
        "mode": "folder",
        "path": "./raw",
    },
    "transcript": {
        "language": "mixed",
        "primary_language": "ar",
        "model": "medium",
        "accuracy": "high",
    },
}


def project_dir(repo_root: Path | None = None) -> Path:
    """Return the absolute path to the configured test project."""
    root = repo_root or find_repo_root()
    return (root / "projects" / PROJECT_NAME).resolve()


def load_test_project(repo_root: Path | None = None) -> Project:
    """Load the configured test project."""
    return get_project(project_dir(repo_root))


def editing_config_for_tests() -> EditingConfig:
    """Return editing settings used by Phase 3 tests and runners."""
    return EditingConfig(
        minimum_pause_duration=EDITING_MINIMUM_PAUSE_DURATION,
        maximum_cut_duration=EDITING_MAXIMUM_CUT_DURATION,
        silence_threshold_db=EDITING_SILENCE_THRESHOLD_DB,
        intro_protected_seconds=EDITING_INTRO_PROTECTED_SECONDS,
        outro_protected_seconds=EDITING_OUTRO_PROTECTED_SECONDS,
        filler_padding_seconds=EDITING_FILLER_PADDING_SECONDS,
    )
