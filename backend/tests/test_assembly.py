"""Integration tests for Phase 2 base video assembly."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.assembly.compose import compose_base_video, save_video_structure
from core.media.project_loader import get_project
from core.media.video import get_video_info
from core.models.transcript import VideoStructure


@pytest.fixture(scope="module")
def phase2_project(ensured_test_project: Path):
    project = get_project(ensured_test_project)
    compose_base_video(project)
    return project


def test_compose_base_video_writes_assembled_file(phase2_project) -> None:
    assembled = phase2_project.out_dir / "assembled.mp4"
    assert assembled.is_file()
    assert assembled.stat().st_size > 0


def test_compose_base_video_writes_video_structure(phase2_project) -> None:
    structure_path = phase2_project.out_dir / "video_structure.json"
    assert structure_path.is_file()

    structure = VideoStructure.model_validate(json.loads(structure_path.read_text(encoding="utf-8")))
    assert structure.layout == "mixed"
    assert structure.duration > 0
    assert len(structure.clips) >= 2


def test_assembled_duration_matches_source_total(phase2_project) -> None:
    structure_path = phase2_project.out_dir / "video_structure.json"
    structure = VideoStructure.model_validate(json.loads(structure_path.read_text(encoding="utf-8")))
    assembled_info = get_video_info(phase2_project.out_dir / "assembled.mp4")

    clip_duration = sum(clip.end - clip.start for clip in structure.clips)
    assert assembled_info.duration == pytest.approx(clip_duration, rel=0.05)


def test_save_video_structure_round_trip(phase2_project) -> None:
    structure_path = phase2_project.out_dir / "video_structure.json"
    structure = VideoStructure.model_validate(json.loads(structure_path.read_text(encoding="utf-8")))
    output = save_video_structure(phase2_project, structure)
    assert output.is_file()
