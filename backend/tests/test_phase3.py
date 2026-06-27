"""Phase 3 tests — editing pipeline."""

from __future__ import annotations

import json
from pathlib import Path

import pytest

from core.assembly.compose import compose_base_video
from core.editing import clean_video
from core.editing.decisions import build_edit_decisions
from core.editing.fillers import detect_fillers
from core.editing.trim import compute_keep_segments
from core.media.ffmpeg_utils import probe_media
from core.media.project_loader import get_project
from core.media.video import get_video_info
from core.models.editing import EditDecision, EditingConfig, EditingResult, FillerWord, PauseRegion
from core.models.transcript import Transcript, TranscriptSegment, WordTimestamp
from core.transcript.persist import save_transcript
from core.transcript.srt import generate_srt
from core.transcript.transcribe import generate_word_timestamps, transcribe_video
from tests.test_config import (
    MIN_EXPECTED_DURATION_REMOVED_SECONDS,
    MIN_EXPECTED_REMOVED_SEGMENTS,
    TRANSCRIPT_LANGUAGE,
    editing_config_for_tests,
)


@pytest.fixture(scope="module")
def phase3_inputs(ensured_test_project: Path):
    project = get_project(ensured_test_project)
    compose_base_video(project)

    transcript_path = project.out_dir / "transcript.json"
    if not transcript_path.is_file():
        transcript = transcribe_video(project, language=TRANSCRIPT_LANGUAGE)
        generate_srt(transcript, project)
        generate_word_timestamps(transcript, project)
        save_transcript(transcript, project)

    return project


@pytest.fixture(scope="module")
def phase3_result(phase3_inputs) -> EditingResult:
    return clean_video(phase3_inputs, settings=editing_config_for_tests())


def test_detect_fillers_english_and_arabic() -> None:
    transcript = Transcript(
        language="mixed",
        segments=[],
        words=[
            WordTimestamp(word="uh", start=1.0, end=1.4),
            WordTimestamp(word="hello", start=2.0, end=2.5),
            WordTimestamp(word="يعني", start=3.0, end=3.4),
            WordTimestamp(word="you", start=4.0, end=4.2),
            WordTimestamp(word="know", start=4.2, end=4.6),
        ],
        source_video="assembled.mp4",
        duration=10.0,
        mode="mixed",
        configured_language="mixed",
    )

    fillers = detect_fillers(transcript)
    words = {item.word for item in fillers}
    assert "uh" in words
    assert "يعني" in words
    assert "you know" in words


def test_build_edit_decisions_respects_protected_intro_outro() -> None:
    config = EditingConfig(intro_protected_seconds=3.0, outro_protected_seconds=3.0)
    pauses = [
        PauseRegion(start=1.0, end=2.5),
        PauseRegion(start=20.0, end=21.5),
        PauseRegion(start=47.0, end=48.5),
    ]
    transcript = Transcript(
        language="en",
        segments=[
            TranscriptSegment(id=0, start=0.0, end=5.0, text="intro speech"),
            TranscriptSegment(id=1, start=5.0, end=40.0, text="main speech"),
            TranscriptSegment(id=2, start=40.0, end=50.0, text="outro speech"),
        ],
        words=[],
        source_video="assembled.mp4",
        duration=50.0,
    )

    decisions = build_edit_decisions(pauses, [], transcript, 50.0, config)
    assert all(decision.start >= 3.0 for decision in decisions)
    assert all(decision.end <= 47.0 for decision in decisions)


def test_build_edit_decisions_skips_long_pauses() -> None:
    config = EditingConfig(maximum_cut_duration=5.0)
    pauses = [PauseRegion(start=10.0, end=16.5)]
    transcript = Transcript(
        language="en",
        segments=[TranscriptSegment(id=0, start=0.0, end=30.0, text="speech")],
        words=[],
        source_video="assembled.mp4",
        duration=30.0,
    )

    decisions = build_edit_decisions(pauses, [], transcript, 30.0, config)
    assert decisions == []


def test_build_edit_decisions_includes_fillers() -> None:
    config = EditingConfig(intro_protected_seconds=0.0, outro_protected_seconds=0.0)
    fillers = [FillerWord(word="uh", start=10.0, end=10.4, language="en")]
    transcript = Transcript(
        language="en",
        segments=[TranscriptSegment(id=0, start=0.0, end=30.0, text="speech")],
        words=[],
        source_video="assembled.mp4",
        duration=30.0,
    )

    decisions = build_edit_decisions([], fillers, transcript, 30.0, config)
    assert len(decisions) == 1
    assert decisions[0].reason == "filler"


def test_compute_keep_segments_removes_middle_pause() -> None:
    decisions = [EditDecision(type="remove", start=10.0, end=12.0, reason="pause")]
    keep = compute_keep_segments(20.0, decisions)
    assert keep == [(0.0, 10.0), (12.0, 20.0)]


def test_clean_video_writes_edited_mp4(phase3_result: EditingResult) -> None:
    assert phase3_result.edited_video.is_file()
    assert phase3_result.edited_video.stat().st_size > 0


def test_edit_decisions_json_exists(phase3_result: EditingResult) -> None:
    path = phase3_result.edited_video.parent / "edit_decisions.json"
    assert path.is_file()
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(payload, list)


def test_removed_segments_json_exists(phase3_result: EditingResult) -> None:
    path = phase3_result.edited_video.parent / "removed_segments.json"
    assert path.is_file()
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert isinstance(payload, list)


def test_editing_report_md_exists(phase3_result: EditingResult) -> None:
    path = phase3_result.edited_video.parent / "editing_report.md"
    assert path.is_file()
    content = path.read_text(encoding="utf-8")
    assert "Editing Summary" in content
    assert "Final Duration" in content


def test_editing_report_json_exists(phase3_result: EditingResult) -> None:
    path = phase3_result.edited_video.parent / "editing_report.json"
    assert path.is_file()
    payload = json.loads(path.read_text(encoding="utf-8"))
    assert "final_duration" in payload
    assert "removed_segments" in payload


def test_editing_actually_removes_content(phase3_result: EditingResult) -> None:
    assert phase3_result.removed_segment_count >= MIN_EXPECTED_REMOVED_SEGMENTS
    assert phase3_result.duration_removed_seconds >= MIN_EXPECTED_DURATION_REMOVED_SECONDS
    assert phase3_result.final_duration < phase3_result.original_duration


def test_edited_duration_is_not_longer_than_source(phase3_result: EditingResult) -> None:
    assert phase3_result.final_duration <= phase3_result.original_duration + 0.5


def test_edited_video_is_valid_media(phase3_result: EditingResult) -> None:
    probe = probe_media(phase3_result.edited_video)
    streams = probe.get("streams", [])
    assert any(stream.get("codec_type") == "video" for stream in streams)
    assert any(stream.get("codec_type") == "audio" for stream in streams)

    info = get_video_info(phase3_result.edited_video)
    assert info.duration > 0


def test_assembled_video_is_preserved(phase3_result: EditingResult) -> None:
    assert phase3_result.source_video.is_file()
    assert phase3_result.source_video.name == "assembled.mp4"
