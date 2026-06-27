"""Editing artifact persistence."""

from __future__ import annotations

import json
from pathlib import Path

from core.models.editing import EditingResult
from core.models.project import Project


def save_edit_decisions(
    result: EditingResult,
    project: Project,
) -> dict[str, Path]:
    """Write editing artifacts to the project ``out/`` directory."""
    project.out_dir.mkdir(parents=True, exist_ok=True)

    decisions_path = project.out_dir / "edit_decisions.json"
    removed_path = project.out_dir / "removed_segments.json"
    report_json_path = project.out_dir / "editing_report.json"
    report_md_path = project.out_dir / "editing_report.md"

    decisions_payload = [decision.model_dump(mode="json") for decision in result.decisions]
    decisions_path.write_text(
        json.dumps(decisions_payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    removed_path.write_text(
        json.dumps(decisions_payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )

    report_payload = _report_payload(result)
    report_json_path.write_text(
        json.dumps(report_payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    report_md_path.write_text(_report_markdown(result), encoding="utf-8")

    return {
        "edit_decisions": decisions_path,
        "removed_segments": removed_path,
        "editing_report_json": report_json_path,
        "editing_report_md": report_md_path,
    }


def _report_payload(result: EditingResult) -> dict:
    return {
        "source_video": str(result.source_video),
        "edited_video": str(result.edited_video),
        "video_duration": _format_duration(result.original_duration),
        "final_duration": _format_duration(result.final_duration),
        "removed_segments": result.removed_segment_count,
        "silence_removed_seconds": round(result.silence_removed_seconds, 3),
        "filler_words": result.filler_count,
        "duration_removed_seconds": round(result.duration_removed_seconds, 3),
        "pause_regions_detected": len(result.pause_regions),
        "filler_words_detected": len(result.filler_words),
    }


def _report_markdown(result: EditingResult) -> str:
    return (
        "# Editing Summary\n\n"
        f"Video Duration:\n{_format_duration(result.original_duration)}\n\n"
        f"Removed:\n{result.removed_segment_count} segments\n\n"
        f"Silence Removed:\n{round(result.silence_removed_seconds, 1)} seconds\n\n"
        f"Filler Words:\n{result.filler_count}\n\n"
        f"Final Duration:\n{_format_duration(result.final_duration)}\n"
    )


def _format_duration(seconds: float) -> str:
    total_seconds = max(0, int(round(seconds)))
    minutes, secs = divmod(total_seconds, 60)
    if minutes:
        return f"{minutes}m {secs}s"
    return f"{secs}s"
