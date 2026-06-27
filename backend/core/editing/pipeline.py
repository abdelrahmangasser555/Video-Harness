"""Phase 3 editing orchestration."""

from __future__ import annotations

import json
from pathlib import Path

from core.editing.decisions import build_edit_decisions
from core.editing.fillers import detect_fillers
from core.editing.pauses import detect_pauses, detect_transcript_gaps, merge_pause_regions
from core.editing.persist import save_edit_decisions
from core.editing.trim import apply_edits
from core.media.video import get_video_info
from core.models.editing import EditingConfig, EditingResult
from core.models.project import Project
from core.models.transcript import Transcript


def clean_video(
    project: Project,
    assembled_name: str = "assembled.mp4",
    edited_name: str = "edited.mp4",
    settings: EditingConfig | None = None,
) -> EditingResult:
    """Run the Phase 3 editing pipeline and write ``edited.mp4``."""
    config = settings or _resolve_editing_settings(project)
    assembled_path = project.out_dir / assembled_name
    if not assembled_path.is_file():
        raise FileNotFoundError(f"assembled video not found: {assembled_path}")

    transcript = _load_project_transcript(project)
    source_info = get_video_info(assembled_path)

    pauses = merge_pause_regions(
        detect_pauses(assembled_path, config, project=project)
        + detect_transcript_gaps(transcript, config)
    )
    fillers = detect_fillers(transcript, config)
    decisions = build_edit_decisions(
        pauses,
        fillers,
        transcript,
        source_info.duration,
        config,
        project,
    )

    edited_path = project.out_dir / edited_name
    apply_edits(assembled_path, decisions, edited_path, duration=source_info.duration)
    edited_info = get_video_info(edited_path)

    silence_removed = sum(
        decision.end - decision.start
        for decision in decisions
        if decision.reason == "pause"
    )
    filler_count = sum(1 for decision in decisions if decision.reason == "filler")

    result = EditingResult(
        source_video=assembled_path.resolve(),
        edited_video=edited_path.resolve(),
        original_duration=source_info.duration,
        final_duration=edited_info.duration,
        decisions=decisions,
        removed_segments=decisions,
        pause_regions=pauses,
        filler_words=fillers,
        silence_removed_seconds=silence_removed,
        filler_count=filler_count,
    )
    save_edit_decisions(result, project)
    return result


def _resolve_editing_settings(project: Project) -> EditingConfig:
    if project.config.editing is not None:
        return project.config.editing
    return EditingConfig()


def _load_project_transcript(project: Project) -> Transcript:
    transcript_path = project.out_dir / "transcript.json"
    if not transcript_path.is_file():
        raise FileNotFoundError(
            f"transcript.json not found in {project.out_dir}; run Phase 2 transcription first"
        )
    payload = json.loads(transcript_path.read_text(encoding="utf-8"))
    return Transcript.model_validate(
        {
            "language": payload.get("language", "unknown"),
            "segments": payload.get("segments", []),
            "words": _load_words(project, payload),
            "source_video": payload.get("source_video", project.out_dir / "assembled.mp4"),
            "duration": float(payload.get("duration", 0.0)),
            "mode": payload.get("mode", "auto"),
            "configured_language": payload.get("configured_language", "auto"),
            "language_probability": payload.get("language_probability"),
        }
    )


def _load_words(project: Project, payload: dict) -> list[dict]:
    words_path = project.out_dir / "words.json"
    if words_path.is_file():
        return json.loads(words_path.read_text(encoding="utf-8"))

    collected: list[dict] = []
    for segment in payload.get("segments", []):
        collected.extend(segment.get("words", []))
    return collected
