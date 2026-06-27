"""Video transition utilities using FFmpeg xfade."""

from __future__ import annotations

from pathlib import Path

from core.composition.ffmpeg_comp import run_xfade_transition, xfade_map
from core.models.composition import VideoSpec


def fade_transition(
    video_a: Path,
    video_b: Path,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Merge two videos with a fade transition."""
    return run_xfade_transition(
        video_a,
        video_b,
        transition=xfade_map("fade"),
        duration=duration,
        output_path=output_path,
        spec=spec,
    )


def crossfade_transition(
    video_a: Path,
    video_b: Path,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Merge two videos with a crossfade transition."""
    return run_xfade_transition(
        video_a,
        video_b,
        transition=xfade_map("crossfade"),
        duration=duration,
        output_path=output_path,
        spec=spec,
    )


def slide_up_transition(
    video_a: Path,
    video_b: Path,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Merge two videos with video_b sliding up from the bottom."""
    return run_xfade_transition(
        video_a,
        video_b,
        transition=xfade_map("slide_up"),
        duration=duration,
        output_path=output_path,
        spec=spec,
    )


def slide_down_transition(
    video_a: Path,
    video_b: Path,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Merge two videos with video_b sliding down from the top."""
    return run_xfade_transition(
        video_a,
        video_b,
        transition=xfade_map("slide_down"),
        duration=duration,
        output_path=output_path,
        spec=spec,
    )


def slide_left_transition(
    video_a: Path,
    video_b: Path,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Merge two videos with video_b sliding in from the right."""
    return run_xfade_transition(
        video_a,
        video_b,
        transition=xfade_map("slide_left"),
        duration=duration,
        output_path=output_path,
        spec=spec,
    )


def slide_right_transition(
    video_a: Path,
    video_b: Path,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Merge two videos with video_b sliding in from the left."""
    return run_xfade_transition(
        video_a,
        video_b,
        transition=xfade_map("slide_right"),
        duration=duration,
        output_path=output_path,
        spec=spec,
    )


def zoom_transition(
    video_a: Path,
    video_b: Path,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Merge two videos with a zoom transition."""
    return run_xfade_transition(
        video_a,
        video_b,
        transition=xfade_map("zoom"),
        duration=duration,
        output_path=output_path,
        spec=spec,
    )


def blur_transition(
    video_a: Path,
    video_b: Path,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Merge two videos with a blur transition."""
    return run_xfade_transition(
        video_a,
        video_b,
        transition=xfade_map("blur"),
        duration=duration,
        output_path=output_path,
        spec=spec,
    )


def wipe_transition(
    video_a: Path,
    video_b: Path,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Merge two videos with a wipe transition."""
    return run_xfade_transition(
        video_a,
        video_b,
        transition=xfade_map("wipe"),
        duration=duration,
        output_path=output_path,
        spec=spec,
    )


def camera_switch_transition(
    video_a: Path,
    video_b: Path,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Merge two videos with a fast camera-switch style transition."""
    return run_xfade_transition(
        video_a,
        video_b,
        transition=xfade_map("camera_switch"),
        duration=duration,
        output_path=output_path,
        spec=spec,
    )


def smooth_fade_transition(
    video_a: Path,
    video_b: Path,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Cinematic crossfade with eased curves (modern default)."""
    return run_xfade_transition(
        video_a,
        video_b,
        transition=xfade_map("smooth"),
        duration=duration,
        output_path=output_path,
        spec=spec,
        easing="in_out_cubic",
        audio_curve="exp",
    )


def dramatic_zoom_transition(
    video_a: Path,
    video_b: Path,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Dramatic zoom transition with quint easing."""
    return run_xfade_transition(
        video_a,
        video_b,
        transition=xfade_map("dramatic"),
        duration=duration,
        output_path=output_path,
        spec=spec,
        easing="in_out_quint",
        audio_curve="esin",
    )


def whip_pan_transition(
    video_a: Path,
    video_b: Path,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Fast whip-pan style transition."""
    return run_xfade_transition(
        video_a,
        video_b,
        transition=xfade_map("whip"),
        duration=duration,
        output_path=output_path,
        spec=spec,
        easing="in_out_expo",
        audio_curve="hsin",
    )


def dissolve_transition(
    video_a: Path,
    video_b: Path,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Soft dissolve suited to explainers and b-roll inserts."""
    return run_xfade_transition(
        video_a,
        video_b,
        transition=xfade_map("dissolve"),
        duration=duration,
        output_path=output_path,
        spec=spec,
        easing="in_out_sine",
        audio_curve="qsin",
    )
