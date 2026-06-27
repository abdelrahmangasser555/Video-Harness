"""FFmpeg and ffprobe helpers."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

from core.models.project import VideoInfo


def require_ffprobe() -> str:
    """Return the ffprobe executable path or raise a clear error."""
    ffprobe = shutil.which("ffprobe")
    if ffprobe is None:
        raise RuntimeError("ffprobe was not found on PATH")
    return ffprobe


def require_ffmpeg() -> str:
    """Return the ffmpeg executable path or raise a clear error."""
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise RuntimeError("ffmpeg was not found on PATH")
    return ffmpeg


def probe_media(path: Path) -> dict:
    """Run ffprobe and return parsed JSON output."""
    ffprobe = require_ffprobe()
    completed = subprocess.run(
        [
            ffprobe,
            "-v",
            "quiet",
            "-print_format",
            "json",
            "-show_format",
            "-show_streams",
            str(path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        stderr = completed.stderr.strip() or "ffprobe failed"
        raise RuntimeError(f"ffprobe failed for {path}: {stderr}")
    return json.loads(completed.stdout)


def parse_video_info(path: Path, probe_data: dict | None = None) -> VideoInfo:
    """Convert ffprobe JSON into a ``VideoInfo`` model."""
    data = probe_data or probe_media(path)
    streams = data.get("streams", [])
    video_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    audio_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    format_data = data.get("format", {})

    if video_stream is None:
        width = 0
        height = 0
        codec = "none"
        fps = 0.0
        resolution = "0x0"
    else:
        width = int(video_stream.get("width", 0))
        height = int(video_stream.get("height", 0))
        codec = str(video_stream.get("codec_name", "unknown"))
        fps = _parse_fps(video_stream.get("avg_frame_rate") or video_stream.get("r_frame_rate"))
        resolution = f"{width}x{height}"

    duration = float(format_data.get("duration", 0.0) or 0.0)
    bitrate_value = format_data.get("bit_rate")
    bitrate = int(bitrate_value) if bitrate_value is not None else None
    audio_channels = None
    if audio_stream is not None and audio_stream.get("channels") is not None:
        audio_channels = int(audio_stream["channels"])

    return VideoInfo(
        path=path.resolve(),
        duration=duration,
        fps=fps,
        codec=codec,
        resolution=resolution,
        width=width,
        height=height,
        audio_channels=audio_channels,
        bitrate=bitrate,
        format=str(format_data.get("format_name", "unknown")),
    )


def _parse_fps(value: str | None) -> float:
    if not value or value == "0/0":
        return 0.0
    if "/" in value:
        numerator, denominator = value.split("/", maxsplit=1)
        denominator_value = float(denominator)
        if denominator_value == 0:
            return 0.0
        return float(numerator) / denominator_value
    return float(value)


def run_ffmpeg(args: list[str]) -> None:
    """Execute ffmpeg with the provided argument list after the executable."""
    ffmpeg = require_ffmpeg()
    completed = subprocess.run(
        [ffmpeg, *args],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        stderr = completed.stderr.strip() or "ffmpeg failed"
        raise RuntimeError(stderr)
