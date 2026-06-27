"""Integration tests for core media video utilities."""

from __future__ import annotations

from pathlib import Path

import pytest

from core.media.project_loader import get_project, get_raw_videos
from core.media.video import (
    classify_video_type,
    extract_audio,
    extract_frames,
    get_video_info,
    merge_videos,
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
    frames_dir = extract_frames(project, interval_seconds=2.0)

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
