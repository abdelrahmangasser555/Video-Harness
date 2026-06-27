"""Phase 1 tests — project loader and media utilities."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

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
from core.models.project import FolderInput, ProjectConfig
from tests.test_config import FRAME_EXTRACT_INTERVAL_SECONDS, PROJECT_NAME


def test_validate_project_creates_missing_directories(ensured_test_project: Path) -> None:
    result = validate_project(ensured_test_project)

    assert result.is_valid is True
    assert (ensured_test_project / "raw").is_dir()
    assert (ensured_test_project / "scenes").is_dir()
    assert (ensured_test_project / "out").is_dir()
    assert (ensured_test_project / "plan.json").is_file()
    assert (ensured_test_project / "plan.md").is_file()


def test_load_project_reads_config(ensured_test_project: Path) -> None:
    project = load_project(ensured_test_project)

    assert project.name == PROJECT_NAME
    assert project.config.style == "tech"
    assert project.config.orientation == "vertical"
    assert isinstance(project.config.input, FolderInput)
    assert project.config.input.path == "./raw"


def test_get_project_returns_validated_project(ensured_test_project: Path) -> None:
    project = get_project(ensured_test_project)

    assert project.root == ensured_test_project.resolve()
    assert project.config.fps == 30


def test_get_raw_videos_finds_project_media(ensured_test_project: Path) -> None:
    project = get_project(ensured_test_project)
    videos = get_raw_videos(project)

    assert len(videos) >= 2
    assert all(path.suffix.lower() == ".mp4" for path in videos)
    assert all(path.exists() for path in videos)


def test_save_project_persists_config(ensured_test_project: Path) -> None:
    project = get_project(ensured_test_project)
    project.config.style = "documentary"
    config_path = save_project(project)

    reloaded = json.loads(config_path.read_text(encoding="utf-8"))
    assert reloaded["style"] == "documentary"

    project.config.style = "tech"
    save_project(project)


def test_load_project_rejects_empty_config(ensured_test_project: Path) -> None:
    config_path = ensured_test_project / "config.json"
    original = config_path.read_text(encoding="utf-8")
    config_path.write_text("", encoding="utf-8")

    try:
        with pytest.raises(ValueError, match="config.json is empty"):
            load_project(ensured_test_project)
    finally:
        config_path.write_text(original, encoding="utf-8")


def test_project_config_validates_resolution() -> None:
    with pytest.raises(ValueError, match="resolution"):
        ProjectConfig.model_validate(
            {
                "style": "tech",
                "branding": {"primary_color": "#000000", "font": "Inter"},
                "orientation": "vertical",
                "fps": 30,
                "resolution": "invalid",
                "input": {"mode": "folder", "path": "./raw"},
            }
        )


@pytest.fixture
def project(ensured_test_project: Path):
    return get_project(ensured_test_project)


def test_get_video_info_reads_metadata(project) -> None:
    videos = get_raw_videos(project)
    info = get_video_info(videos[0])

    assert info.duration > 0
    assert info.width > 0
    assert info.height > 0
    assert info.codec != "none"
    assert info.format
    assert "x" in info.resolution


def test_extract_audio_writes_wav(project) -> None:
    output = extract_audio(project)

    assert output == project.out_dir / "extracted_audio.wav"
    assert output.is_file()
    assert output.stat().st_size > 0


def test_extract_frames_writes_jpegs(project) -> None:
    frames_dir = extract_frames(project, interval_seconds=FRAME_EXTRACT_INTERVAL_SECONDS)

    assert frames_dir == project.out_dir / "frames"
    frames = list(frames_dir.glob("frame_*.jpg"))
    assert frames
    assert all(frame.stat().st_size > 0 for frame in frames)


def test_classify_video_type_returns_supported_label(project) -> None:
    videos = get_raw_videos(project)
    classification = classify_video_type(videos[0])

    assert classification in {
        "headshot",
        "screen_recording",
        "audio_only",
        "mixed",
        "presentation",
        "unknown",
    }


def test_merge_videos_writes_assembled_file(project) -> None:
    output = merge_videos(project)

    assert output == project.out_dir / "assembled.mp4"
    assert output.is_file()
    assert output.stat().st_size > 0

    merged_info = get_video_info(output)
    assert merged_info.duration > 0
