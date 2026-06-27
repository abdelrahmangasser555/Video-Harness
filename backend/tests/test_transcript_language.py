"""Unit tests for transcript language resolution."""

from __future__ import annotations

from pathlib import Path

from core.models.project import Branding, FolderInput, Project, ProjectConfig, TranscriptConfig
from core.transcript.language import (
    arabic_initial_prompt,
    contains_arabic_script,
    contains_latin_script,
    resolve_asr_options,
    resolve_transcription_settings,
    segment_alignment_language,
)
from tests.sample_data import SAMPLE_PROJECT_CONFIG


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


def test_resolve_transcription_settings_arabic() -> None:
    settings = resolve_transcription_settings(_project_with_transcript("ar"))
    assert settings.whisper_language == "ar"
    assert settings.mode == "fixed"
    assert settings.configured_language == "ar"


def test_resolve_transcription_settings_auto() -> None:
    settings = resolve_transcription_settings(_project_with_transcript("auto"))
    assert settings.whisper_language is None
    assert settings.mode == "auto"


def test_resolve_transcription_settings_mixed_defaults_to_arabic_primary() -> None:
    settings = resolve_transcription_settings(_project_with_transcript("mixed"))
    assert settings.whisper_language is None
    assert settings.mode == "mixed"
    assert settings.primary_language == "ar"
    assert settings.accuracy == "high"


def test_resolve_asr_options_high_accuracy() -> None:
    settings = resolve_transcription_settings(_project_with_transcript("mixed"))
    options = resolve_asr_options(settings)
    assert options["beam_size"] >= 8
    assert options["condition_on_previous_text"] is False
    if settings.hotwords:
        assert "hotwords" in options


def test_segment_alignment_language_splits_scripts() -> None:
    assert segment_alignment_language("مرحبا بالعالم") == "ar"
    assert segment_alignment_language("hello world") == "en"
    assert segment_alignment_language("مرحبا API") == "ar"


def test_sample_project_config_includes_transcript() -> None:
    config = ProjectConfig.model_validate(SAMPLE_PROJECT_CONFIG)
    assert config.transcript is not None
    assert config.transcript.language == "mixed"
    assert config.transcript.primary_language == "ar"
    assert config.transcript.accuracy == "high"


def test_explicit_language_overrides_project_config() -> None:
    project = _project_with_transcript("ar")
    settings = resolve_transcription_settings(project, language="en")
    assert settings.whisper_language == "en"
    assert settings.configured_language == "en"


def test_arabic_initial_prompt_contains_arabic_script() -> None:
    assert contains_arabic_script(arabic_initial_prompt())


def test_contains_latin_script_detects_english() -> None:
    assert contains_latin_script("hello")
    assert not contains_latin_script("مرحبا")