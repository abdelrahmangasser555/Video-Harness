"""Motion animation utilities."""

from __future__ import annotations

from pathlib import Path

from core.composition.ffmpeg_comp import (
    DEFAULT_SPEC,
    encode_with_filter,
    ensure_parent,
    get_media_duration,
    scale_video_filter,
)
from core.composition.hooks.hooks import apply_hook
from core.models.composition import VideoHook, VideoSpec


def _zoompan_pass(
    video_path: Path,
    output_path: Path,
    *,
    z_expr: str,
    x_expr: str = "iw/2-(iw/zoom/2)",
    y_expr: str = "ih/2-(ih/zoom/2)",
    spec: VideoSpec | None = None,
) -> Path:
    """Run zoompan with ``d=1`` so every input frame is preserved (no freeze)."""
    video_spec = spec or DEFAULT_SPEC
    duration = get_media_duration(video_path)
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "base"),
            (
                f"[base]zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':"
                f"d=1:s={video_spec.width}x{video_spec.height}:fps={video_spec.fps}[vout]"
            ),
        ]
    )
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[video_path],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
        duration=duration,
    )


def zoom_in(
    video_path: Path,
    duration: float,
    strength: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Apply a visible zoom-in over the full clip."""
    video_spec = spec or DEFAULT_SPEC
    clip_duration = min(duration, get_media_duration(video_path))
    total_frames = max(int(clip_duration * video_spec.fps), 1)
    zoom_delta = max(strength, 0.08)
    return _zoompan_pass(
        video_path,
        output_path,
        z_expr=f"1+{zoom_delta}*on/{total_frames}",
        spec=spec,
    )


def zoom_out(
    video_path: Path,
    duration: float,
    strength: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Apply a visible zoom-out over the full clip."""
    video_spec = spec or DEFAULT_SPEC
    clip_duration = min(duration, get_media_duration(video_path))
    total_frames = max(int(clip_duration * video_spec.fps), 1)
    start_zoom = 1.0 + max(strength, 0.08)
    return _zoompan_pass(
        video_path,
        output_path,
        z_expr=f"{start_zoom}-{max(strength, 0.08)}*on/{total_frames}",
        spec=spec,
    )


def pan_left(
    video_path: Path,
    duration: float,
    strength: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Pan the frame to the left."""
    video_spec = spec or DEFAULT_SPEC
    total_frames = max(int(min(duration, get_media_duration(video_path)) * video_spec.fps), 1)
    step = max(strength, 1.0)
    return _zoompan_pass(
        video_path,
        output_path,
        z_expr="1.12",
        x_expr=f"min(iw*0.12*{step}*on/{total_frames},iw-iw/zoom)",
        spec=spec,
    )


def pan_right(
    video_path: Path,
    duration: float,
    strength: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Pan the frame to the right."""
    video_spec = spec or DEFAULT_SPEC
    total_frames = max(int(min(duration, get_media_duration(video_path)) * video_spec.fps), 1)
    step = max(strength, 1.0)
    return _zoompan_pass(
        video_path,
        output_path,
        z_expr="1.12",
        x_expr=f"max(iw-iw/zoom-iw*0.12*{step}*on/{total_frames},0)",
        spec=spec,
    )


def move_up(
    video_path: Path,
    duration: float,
    strength: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Move the frame upward."""
    video_spec = spec or DEFAULT_SPEC
    total_frames = max(int(min(duration, get_media_duration(video_path)) * video_spec.fps), 1)
    step = max(strength, 1.0)
    return _zoompan_pass(
        video_path,
        output_path,
        z_expr="1.08",
        y_expr=f"min(ih*0.08*{step}*on/{total_frames},ih-ih/zoom)",
        spec=spec,
    )


def move_down(
    video_path: Path,
    duration: float,
    strength: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Move the frame downward."""
    video_spec = spec or DEFAULT_SPEC
    total_frames = max(int(min(duration, get_media_duration(video_path)) * video_spec.fps), 1)
    step = max(strength, 1.0)
    return _zoompan_pass(
        video_path,
        output_path,
        z_expr="1.08",
        y_expr=f"max(ih-ih/zoom-ih*0.08*{step}*on/{total_frames},0)",
        spec=spec,
    )


def opacity_animation(
    video_path: Path,
    duration: float,
    strength: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Fade opacity in and out over the clip."""
    video_spec = spec or DEFAULT_SPEC
    clip_duration = min(duration, get_media_duration(video_path))
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "base"),
            f"[base]format=rgba,fade=t=in:st=0:d={clip_duration * 0.3}:alpha=1,"
            f"fade=t=out:st={max(clip_duration - clip_duration * 0.3, 0.1)}:d={clip_duration * 0.3}:alpha=1[vout]",
        ]
    )
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[video_path],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
        duration=clip_duration,
    )


def bounce_animation(
    video_path: Path,
    duration: float,
    strength: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Apply a subtle vertical bounce motion."""
    video_spec = spec or DEFAULT_SPEC
    total_frames = max(int(min(duration, get_media_duration(video_path)) * video_spec.fps), 1)
    amplitude = max(strength, 1.0)
    return _zoompan_pass(
        video_path,
        output_path,
        z_expr="1.04",
        y_expr=f"ih/2-(ih/zoom/2)+{amplitude}*sin(2*PI*on/{total_frames})",
        spec=spec,
    )


def shake_animation(
    video_path: Path,
    duration: float,
    strength: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Apply a horizontal shake motion."""
    video_spec = spec or DEFAULT_SPEC
    total_frames = max(int(min(duration, get_media_duration(video_path)) * video_spec.fps), 1)
    amplitude = max(strength, 1.0)
    return _zoompan_pass(
        video_path,
        output_path,
        z_expr="1.06",
        x_expr=f"iw/2-(iw/zoom/2)+{amplitude}*sin(20*PI*on/{total_frames})",
        spec=spec,
    )


def rotate_animation(
    video_path: Path,
    duration: float,
    strength: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Rotate the clip slightly over time."""
    video_spec = spec or DEFAULT_SPEC
    clip_duration = min(duration, get_media_duration(video_path))
    angle = max(strength, 0.5)
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "base"),
            f"[base]rotate=PI*{angle}/180*sin(2*PI*t/{max(clip_duration, 0.1)}):fillcolor=black@0.0[vout]",
        ]
    )
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[video_path],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
        duration=clip_duration,
    )


def blur_animation(
    video_path: Path,
    duration: float,
    strength: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Animate blur in and out over the clip."""
    video_spec = spec or DEFAULT_SPEC
    clip_duration = min(duration, get_media_duration(video_path))
    radius = max(int(strength), 1)
    duration_value = max(clip_duration, 0.1)
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "base"),
            "[base]split[sharp][blur_src]",
            f"[blur_src]gblur=sigma={radius}[blurred]",
            (
                f"[sharp][blurred]blend=all_expr="
                f"'A*(1-min(T/{duration_value},1))+B*min(T/{duration_value},1)'[vout]"
            ),
        ]
    )
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[video_path],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
        duration=clip_duration,
    )


def punch_in_cut(
    video_path: Path,
    output_path: Path,
    *,
    punch_at: float = 2.0,
    punch_duration: float = 0.45,
    peak_zoom: float = 1.35,
    spec: VideoSpec | None = None,
) -> Path:
    """Apply a punch-in hook at a specific timestamp."""
    return apply_hook(
        video_path,
        VideoHook(
            hook_type="punch_in",
            at_seconds=punch_at,
            duration=punch_duration,
            intensity=peak_zoom,
        ),
        output_path,
        spec=spec,
    )


def punch_out_cut(
    video_path: Path,
    output_path: Path,
    *,
    punch_at: float = 2.0,
    punch_duration: float = 0.45,
    start_zoom: float = 1.35,
    spec: VideoSpec | None = None,
) -> Path:
    """Apply a punch-out hook at a specific timestamp."""
    return apply_hook(
        video_path,
        VideoHook(
            hook_type="punch_out",
            at_seconds=punch_at,
            duration=punch_duration,
            intensity=start_zoom,
        ),
        output_path,
        spec=spec,
    )


def ken_burns_reveal(
    video_path: Path,
    output_path: Path,
    *,
    duration: float | None = None,
    zoom_end: float = 1.25,
    spec: VideoSpec | None = None,
) -> Path:
    """Slow Ken Burns zoom used in modern explainers and b-roll."""
    video_spec = spec or DEFAULT_SPEC
    clip_duration = duration or get_media_duration(video_path)
    clip_duration = min(clip_duration, get_media_duration(video_path))
    total_frames = max(int(clip_duration * video_spec.fps), 1)
    zoom_delta = max(zoom_end - 1.0, 0.12)
    return _zoompan_pass(
        video_path,
        output_path,
        z_expr=f"1+{zoom_delta}*on/{total_frames}",
        spec=spec,
    )
