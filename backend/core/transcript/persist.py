"""Transcript persistence utilities."""

from __future__ import annotations

import json
from pathlib import Path

from core.models.project import Project
from core.models.transcript import LanguageInfo, SegmentTimestamp, Transcript


def save_transcript(
    transcript: Transcript,
    project: Project,
) -> dict[str, Path]:
    """Save transcript artifacts to the project ``out/`` directory."""
    project.out_dir.mkdir(parents=True, exist_ok=True)

    transcript_path = project.out_dir / "transcript.json"
    timestamps_path = project.out_dir / "timestamps.json"
    language_path = project.out_dir / "language.json"

    transcript_path.write_text(
        json.dumps(_transcript_payload(transcript), indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    timestamps = [
        SegmentTimestamp(
            id=segment.id,
            start=segment.start,
            end=segment.end,
            text=segment.text,
        ).model_dump(mode="json")
        for segment in transcript.segments
    ]
    timestamps_path.write_text(
        json.dumps(timestamps, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    language_info = LanguageInfo(
        language=transcript.language,
        probability=transcript.language_probability,
        mode=transcript.mode,
    )
    language_path.write_text(
        json.dumps(language_info.model_dump(mode="json"), indent=2) + "\n",
        encoding="utf-8",
    )

    return {
        "transcript": transcript_path,
        "timestamps": timestamps_path,
        "language": language_path,
    }


def _transcript_payload(transcript: Transcript) -> dict:
    return {
        "language": transcript.language,
        "configured_language": transcript.configured_language,
        "mode": transcript.mode,
        "language_probability": transcript.language_probability,
        "duration": transcript.duration,
        "source_video": str(transcript.source_video),
        "segments": [segment.model_dump(mode="json") for segment in transcript.segments],
        "word_count": len(transcript.words),
    }
