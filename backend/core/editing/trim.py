"""FFmpeg trimming and edit application."""

from __future__ import annotations

import shutil
import tempfile
from pathlib import Path

from pydub import AudioSegment

from core.media.ffmpeg_utils import probe_media, run_ffmpeg
from core.media.video import get_video_info
from core.models.editing import EditDecision


def trim_video_segments(
    source_video: str | Path,
    keep_segments: list[tuple[float, float]],
    output_path: str | Path,
) -> Path:
    """Concatenate kept timeline ranges into ``edited.mp4``."""
    source = Path(source_video).resolve()
    output = Path(output_path).resolve()
    output.parent.mkdir(parents=True, exist_ok=True)

    if not source.is_file():
        raise FileNotFoundError(f"source video not found: {source}")

    if not keep_segments:
        shutil.copy2(source, output)
        return output

    duration = get_video_info(source).duration
    normalized_segments = _normalize_keep_segments(keep_segments, duration)
    if not normalized_segments:
        shutil.copy2(source, output)
        return output

    if _is_full_video_segment(normalized_segments, duration):
        shutil.copy2(source, output)
        return output

    if len(normalized_segments) == 1:
        start, end = normalized_segments[0]
        _export_segment(source, start, end, output)
        return output

    with tempfile.TemporaryDirectory(prefix="videoos-edit-") as temp_dir:
        temp_root = Path(temp_dir)
        segment_paths: list[Path] = []
        for index, (start, end) in enumerate(normalized_segments):
            segment_path = temp_root / f"segment_{index:04d}.mp4"
            _export_segment(source, start, end, segment_path)
            segment_paths.append(segment_path)

        concat_file = temp_root / "concat.txt"
        concat_lines = []
        for segment_path in segment_paths:
            escaped = str(segment_path.resolve()).replace("'", "'\\''")
            concat_lines.append(f"file '{escaped}'")
        concat_file.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")

        run_ffmpeg(
            [
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_file),
                "-c",
                "copy",
                str(output),
            ]
        )

    _validate_output_duration(source, output)
    return output


def apply_edits(
    source_video: str | Path,
    decisions: list[EditDecision],
    output_path: str | Path,
    duration: float | None = None,
) -> Path:
    """Apply removal decisions and write ``edited.mp4``."""
    source = Path(source_video).resolve()
    if duration is None:
        duration = get_video_info(source).duration
    keep_segments = compute_keep_segments(duration, decisions)
    return trim_video_segments(source, keep_segments, output_path)


def compute_keep_segments(
    duration: float,
    decisions: list[EditDecision],
) -> list[tuple[float, float]]:
    """Convert removal decisions into kept timeline intervals."""
    if duration <= 0:
        return []

    removals = _merge_removals(
        [(decision.start, decision.end) for decision in decisions if decision.type == "remove"]
    )
    if not removals:
        return [(0.0, duration)]

    keep_segments: list[tuple[float, float]] = []
    cursor = 0.0
    for start, end in removals:
        if start > cursor:
            keep_segments.append((cursor, start))
        cursor = max(cursor, end)
    if cursor < duration:
        keep_segments.append((cursor, duration))
    return keep_segments


def _export_segment(source: Path, start: float, end: float, output: Path) -> None:
    run_ffmpeg(
        [
            "-y",
            "-ss",
            f"{start:.3f}",
            "-to",
            f"{end:.3f}",
            "-i",
            str(source),
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "18",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(output),
        ]
    )


def _normalize_keep_segments(
    keep_segments: list[tuple[float, float]],
    duration: float,
) -> list[tuple[float, float]]:
    normalized: list[tuple[float, float]] = []
    for start, end in keep_segments:
        clipped_start = max(0.0, min(start, duration))
        clipped_end = max(0.0, min(end, duration))
        if clipped_end - clipped_start >= 0.05:
            normalized.append((clipped_start, clipped_end))
    return normalized


def _is_full_video_segment(segments: list[tuple[float, float]], duration: float) -> bool:
    if len(segments) != 1:
        return False
    start, end = segments[0]
    return start <= 0.05 and end >= duration - 0.05


def _merge_removals(removals: list[tuple[float, float]]) -> list[tuple[float, float]]:
    if not removals:
        return []
    sorted_removals = sorted(removals, key=lambda item: item[0])
    merged = [sorted_removals[0]]
    for start, end in sorted_removals[1:]:
        previous_start, previous_end = merged[-1]
        if start <= previous_end:
            merged[-1] = (previous_start, max(previous_end, end))
        else:
            merged.append((start, end))
    return merged


def _validate_output_duration(source: Path, output: Path) -> None:
    source_probe = probe_media(source)
    output_probe = probe_media(output)
    source_audio = next(
        (stream for stream in source_probe.get("streams", []) if stream.get("codec_type") == "audio"),
        None,
    )
    output_audio = next(
        (stream for stream in output_probe.get("streams", []) if stream.get("codec_type") == "audio"),
        None,
    )
    if source_audio is not None and output_audio is None:
        raise RuntimeError("edited video is missing an audio stream")

    edited_audio = AudioSegment.from_file(output)
    if edited_audio.duration_seconds <= 0:
        raise RuntimeError("edited video audio track is empty")
