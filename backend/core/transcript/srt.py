"""SRT generation from transcript objects."""

from __future__ import annotations

from pathlib import Path

from core.models.project import Project
from core.models.transcript import Transcript


def generate_srt(
    transcript: Transcript,
    project: Project,
    output_name: str = "transcript.srt",
) -> Path:
    """Generate ``out/transcript.srt`` from a transcript object."""
    output_path = project.out_dir / output_name
    project.out_dir.mkdir(parents=True, exist_ok=True)

    lines: list[str] = []
    for index, segment in enumerate(transcript.segments, start=1):
        lines.append(str(index))
        lines.append(
            f"{_format_srt_time(segment.start)} --> {_format_srt_time(segment.end)}"
        )
        lines.append(segment.text)
        lines.append("")

    output_path.write_text("\n".join(lines).strip() + "\n", encoding="utf-8")
    return output_path


def _format_srt_time(seconds: float) -> str:
    total_milliseconds = max(int(round(seconds * 1000)), 0)
    hours = total_milliseconds // 3_600_000
    minutes = (total_milliseconds % 3_600_000) // 60_000
    secs = (total_milliseconds % 60_000) // 1000
    millis = total_milliseconds % 1000
    return f"{hours:02d}:{minutes:02d}:{secs:02d},{millis:03d}"
