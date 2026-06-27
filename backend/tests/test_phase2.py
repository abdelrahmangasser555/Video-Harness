"""Phase 2 tests — assembly and transcript pipeline."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.assembly.compose import compose_base_video, save_video_structure
from core.media.project_loader import get_project
from core.models.project import Branding, FolderInput, Project, ProjectConfig, TranscriptConfig
from core.models.transcript import VideoStructure
from core.media.video import get_video_info
from core.transcript.language import (
    contains_arabic_script,
    contains_latin_script,
    normalize_language_code,
    resolve_asr_options,
    resolve_transcription_settings,
    segment_alignment_language,
)
from core.transcript.persist import save_transcript
from core.transcript.segments import detect_scene_segments
from core.transcript.srt import generate_srt
from core.transcript.transcribe import generate_word_timestamps, transcribe_video
from tests.test_config import SAMPLE_PROJECT_CONFIG, TRANSCRIPT_LANGUAGE


@pytest.fixture(scope="module")
def phase2_project(ensured_test_project: Path):
    project = get_project(ensured_test_project)
    compose_base_video(project)
    return project


@pytest.fixture(scope="module")
def mixed_transcript(phase2_project):
    return transcribe_video(phase2_project, language=TRANSCRIPT_LANGUAGE)


@pytest.fixture(scope="module")
def phase2_artifacts(phase2_project, mixed_transcript):
    generate_srt(mixed_transcript, phase2_project)
    generate_word_timestamps(mixed_transcript, phase2_project)
    save_transcript(mixed_transcript, phase2_project)
    detect_scene_segments(phase2_project)
    return phase2_project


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


def test_transcribe_video_returns_segments(mixed_transcript) -> None:
    assert mixed_transcript.segments
    assert mixed_transcript.duration > 0
    assert mixed_transcript.configured_language == "mixed"
    assert all(segment.end >= segment.start for segment in mixed_transcript.segments)


def test_transcribe_video_generates_word_timestamps(mixed_transcript) -> None:
    assert mixed_transcript.words
    first_word = mixed_transcript.words[0]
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


def _project_with_transcript(language: str) -> Project:
    config = ProjectConfig(
        style="tech",
        branding=Branding(primary_color="#000000", font="Inter"),
        orientation="vertical",
        fps=30,
        resolution="1080x1920",
        input=FolderInput(path="./raw"),
        transcript=TranscriptConfig(language=language),
    )
    return Project(name="demo", root=Path("/tmp/demo"), config=config)


def test_resolve_transcription_settings_mixed_defaults_to_arabic_primary() -> None:
    settings = resolve_transcription_settings(_project_with_transcript("mixed"))
    assert settings.whisper_language is None
    assert settings.mode == "mixed"
    assert settings.primary_language == "ar"


def test_resolve_asr_options_high_accuracy() -> None:
    settings = resolve_transcription_settings(_project_with_transcript("mixed"))
    options = resolve_asr_options(settings)
    assert options["beam_size"] >= 8
    assert options["condition_on_previous_text"] is False


def test_segment_alignment_language_splits_scripts() -> None:
    assert segment_alignment_language("مرحبا بالعالم") == "ar"
    assert segment_alignment_language("hello world") == "en"
    assert segment_alignment_language("مرحبا API") == "ar"


def test_normalize_language_code_supports_arabic_variants() -> None:
    assert normalize_language_code("ar") == "ar"
    assert normalize_language_code("arb") == "ar"


def test_contains_arabic_script_detects_arabic_text() -> None:
    assert contains_arabic_script("مرحبا بالعالم")
    assert not contains_arabic_script("hello world")


def test_contains_latin_script_detects_english() -> None:
    assert contains_latin_script("hello")
    assert not contains_latin_script("مرحبا")


def test_sample_project_config_includes_transcript() -> None:
    config = ProjectConfig.model_validate(SAMPLE_PROJECT_CONFIG)
    assert config.transcript is not None
    assert config.transcript.language == "mixed"
