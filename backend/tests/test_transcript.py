"""Integration tests for Phase 2 transcript pipeline."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.assembly.compose import compose_base_video
from core.media.project_loader import get_project
from core.models.project import ProjectConfig, TranscriptConfig
from core.transcript.language import contains_arabic_script, normalize_language_code
from core.transcript.persist import save_transcript
from core.transcript.segments import detect_scene_segments
from core.transcript.srt import generate_srt
from core.transcript.transcribe import generate_word_timestamps, transcribe_video


@pytest.fixture(scope="module")
def assembled_project(ensured_test_project: Path):
    project = get_project(ensured_test_project)
    compose_base_video(project)
    return project


@pytest.fixture(scope="module")
def english_transcript(assembled_project):
    return transcribe_video(assembled_project, language="en")


@pytest.fixture(scope="module")
def arabic_transcript(assembled_project):
    return transcribe_video(assembled_project, language="ar")


@pytest.fixture(scope="module")
def mixed_transcript(assembled_project):
    return transcribe_video(assembled_project, language="mixed")


@pytest.fixture(scope="module")
def auto_transcript(assembled_project):
    project = assembled_project.model_copy(
        update={
            "config": assembled_project.config.model_copy(
                update={"transcript": TranscriptConfig(language="auto", primary_language="ar")},
            )
        }
    )
    return transcribe_video(project)


@pytest.fixture(scope="module")
def phase2_artifacts(assembled_project, mixed_transcript):
    generate_srt(mixed_transcript, assembled_project)
    generate_word_timestamps(mixed_transcript, assembled_project)
    save_transcript(mixed_transcript, assembled_project)
    detect_scene_segments(assembled_project)
    return assembled_project


def test_transcribe_video_returns_segments(english_transcript) -> None:
    assert english_transcript.segments
    assert english_transcript.duration > 0
    assert english_transcript.language == "en"
    assert english_transcript.configured_language == "en"
    assert all(segment.end >= segment.start for segment in english_transcript.segments)


def test_transcribe_video_generates_word_timestamps(english_transcript) -> None:
    assert english_transcript.words
    first_word = english_transcript.words[0]
    assert first_word.word
    assert first_word.end >= first_word.start


def test_generate_srt_writes_file(phase2_artifacts) -> None:
    srt_path = phase2_artifacts.out_dir / "transcript.srt"
    assert srt_path.is_file()
    content = srt_path.read_text(encoding="utf-8")
    assert "-->" in content
    assert content.strip()


def test_generate_word_timestamps_writes_file(phase2_artifacts) -> None:
    words_path = phase2_artifacts.out_dir / "words.json"
    assert words_path.is_file()
    words = json.loads(words_path.read_text(encoding="utf-8"))
    assert isinstance(words, list)
    assert words
    assert {"word", "start", "end"} <= set(words[0].keys())


def test_save_transcript_writes_json_files(phase2_artifacts) -> None:
    transcript_path = phase2_artifacts.out_dir / "transcript.json"
    timestamps_path = phase2_artifacts.out_dir / "timestamps.json"
    language_path = phase2_artifacts.out_dir / "language.json"

    assert transcript_path.is_file()
    assert timestamps_path.is_file()
    assert language_path.is_file()

    transcript_data = json.loads(transcript_path.read_text(encoding="utf-8"))
    timestamps_data = json.loads(timestamps_path.read_text(encoding="utf-8"))
    language_data = json.loads(language_path.read_text(encoding="utf-8"))

    assert transcript_data["segments"]
    assert transcript_data["configured_language"] == "mixed"
    assert timestamps_data
    assert language_data["mode"] == "mixed"


def test_detect_scene_segments_writes_file(phase2_artifacts) -> None:
    segments_path = phase2_artifacts.out_dir / "scene_segments.json"
    assert segments_path.is_file()

    segments = json.loads(segments_path.read_text(encoding="utf-8"))
    assert segments
    assert segments[0]["id"].startswith("segment_")
    assert segments[0]["end"] > segments[0]["start"]


def test_english_transcription_language(english_transcript) -> None:
    assert english_transcript.language == "en"
    assert english_transcript.mode == "fixed"
    assert english_transcript.segments


def test_arabic_transcription_runs(arabic_transcript) -> None:
    assert arabic_transcript.language == "ar"
    assert arabic_transcript.mode == "fixed"
    assert arabic_transcript.configured_language == "ar"
    assert arabic_transcript.segments


def test_mixed_transcription_runs(mixed_transcript) -> None:
    assert mixed_transcript.mode == "mixed"
    assert mixed_transcript.configured_language == "mixed"
    assert mixed_transcript.segments


def test_arabic_transcription_uses_project_config(assembled_project) -> None:
    project = assembled_project.model_copy(
        update={
            "config": assembled_project.config.model_copy(
                update={"transcript": TranscriptConfig(language="ar", primary_language="ar")},
            )
        }
    )
    transcript = transcribe_video(project, language="ar")
    assert transcript.configured_language == "ar"
    assert transcript.language == "ar"
    assert transcript.mode == "fixed"


def test_auto_language_detection_runs(auto_transcript) -> None:
    assert auto_transcript.language
    assert auto_transcript.mode == "auto"
    assert auto_transcript.configured_language == "auto"
    assert auto_transcript.segments


def test_normalize_language_code_supports_arabic_variants() -> None:
    assert normalize_language_code("ar") == "ar"
    assert normalize_language_code("arb") == "ar"
    assert normalize_language_code("ara") == "ar"


def test_contains_arabic_script_detects_arabic_text() -> None:
    assert contains_arabic_script("مرحبا بالعالم")
    assert not contains_arabic_script("hello world")


def test_project_config_accepts_transcript_language() -> None:
    config = ProjectConfig.model_validate(
        {
            **{
                "style": "tech",
                "branding": {"primary_color": "#000000", "font": "Inter"},
                "orientation": "vertical",
                "fps": 30,
                "resolution": "1080x1920",
                "input": {"mode": "folder", "path": "./raw"},
            },
            "transcript": {"language": "ar"},
        }
    )
    assert config.transcript is not None
    assert config.transcript.language == "ar"
