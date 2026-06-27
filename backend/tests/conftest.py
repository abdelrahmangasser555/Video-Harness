"""Shared pytest fixtures for VideoOS backend tests."""

from __future__ import annotations

import json
import os
from pathlib import Path

import pytest

os.environ.setdefault("VIDEOOS_WHISPER_MODEL", "tiny")

from core.paths import find_repo_root, prepare_huggingface_cache

prepare_huggingface_cache()

from tests.sample_data import SAMPLE_PROJECT_CONFIG


@pytest.fixture(scope="session")
def repo_root() -> Path:
    """Return the repository root directory."""
    return find_repo_root(Path(__file__).resolve().parents[2])


@pytest.fixture(scope="session")
def test_project_path(repo_root: Path) -> Path:
    """Return the canonical integration project path."""
    return repo_root / "projects" / "project_test_001"


@pytest.fixture(scope="session")
def ensured_test_project(test_project_path: Path) -> Path:
    """Ensure ``project_test_001`` has a valid declarative layout and config."""
    test_project_path.mkdir(parents=True, exist_ok=True)
    (test_project_path / "raw").mkdir(parents=True, exist_ok=True)
    (test_project_path / "scenes").mkdir(parents=True, exist_ok=True)
    (test_project_path / "out").mkdir(parents=True, exist_ok=True)

    config_path = test_project_path / "config.json"
    if not config_path.read_text(encoding="utf-8").strip():
        config_path.write_text(
            json.dumps(SAMPLE_PROJECT_CONFIG, indent=2) + "\n",
            encoding="utf-8",
        )

    plan_json = test_project_path / "plan.json"
    if not plan_json.read_text(encoding="utf-8").strip():
        plan_json.write_text("{}\n", encoding="utf-8")

    plan_md = test_project_path / "plan.md"
    if not plan_md.read_text(encoding="utf-8").strip():
        plan_md.write_text("# Plan\n", encoding="utf-8")

    return test_project_path
