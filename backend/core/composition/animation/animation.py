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
from core.models.composition import VideoSpec


def _animated_filter(
    video_path: Path,
    output_path: Path,
    video_filter: str,
    spec: VideoSpec | None = None,
) -> Path:
    video_spec = spec or DEFAULT_SPEC
    duration = get_media_duration(video_path)
    frames = max(int(duration * video_spec.fps), 1)
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "base"),
            f"[base]{video_filter}:d={frames}:s={video_spec.width}x{video_spec.height}:fps={video_spec.fps}[vout]",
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
    """Apply a zoom-in animation over the clip duration."""
    rate = max(strength, 0.01)
    zoom_expr = f"zoom+{rate / max(duration, 0.1)}"
    return _animated_filter(
        video_path,
        output_path,
        f"zoompan=z='if(lte(zoom,1.0),1.0,min({zoom_expr},1.5))':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
        spec=spec,
    )


def zoom_out(
    video_path: Path,
    duration: float,
    strength: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Apply a zoom-out animation over the clip duration."""
    rate = max(strength, 0.01)
    return _animated_filter(
        video_path,
        output_path,
        f"zoompan=z='if(gte(zoom,1.5),1.5,max(1.0,zoom-{rate / max(duration, 0.1)}))':"
        f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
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
    step = max(strength, 1.0)
    return _animated_filter(
        video_path,
        output_path,
        f"zoompan=z=1.1:x='min(iw*{step}/{max(duration, 0.1)}*on,iw-iw/zoom)':y='(ih-ih/zoom)/2'",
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
    step = max(strength, 1.0)
    return _animated_filter(
        video_path,
        output_path,
        f"zoompan=z=1.1:x='max(iw-iw/zoom-iw*{step}/{max(duration, 0.1)}*on,0)':y='(ih-ih/zoom)/2'",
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
    step = max(strength, 1.0)
    return _animated_filter(
        video_path,
        output_path,
        f"zoompan=z=1.05:x='(iw-iw/zoom)/2':y='min(ih*{step}/{max(duration, 0.1)}*on,ih-ih/zoom)'",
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
    step = max(strength, 1.0)
    return _animated_filter(
        video_path,
        output_path,
        f"zoompan=z=1.05:x='(iw-iw/zoom)/2':y='max(ih-ih/zoom-ih*{step}/{max(duration, 0.1)}*on,0)'",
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
    alpha = min(max(strength, 0.1), 1.0)
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "base"),
            f"[base]format=rgba,fade=t=in:st=0:d={duration * 0.3}:alpha=1,"
            f"fade=t=out:st={max(duration - duration * 0.3, 0.1)}:d={duration * 0.3}:alpha=1[vout]",
        ]
    )
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[video_path],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
    )


def bounce_animation(
    video_path: Path,
    duration: float,
    strength: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Apply a subtle vertical bounce motion."""
    amplitude = max(strength, 1.0)
    return _animated_filter(
        video_path,
        output_path,
        f"zoompan=z=1.02:x='(iw-iw/zoom)/2':y='(ih-ih/zoom)/2+{amplitude}*sin(2*PI*on/{max(duration, 0.1)})'",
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
    amplitude = max(strength, 1.0)
    return _animated_filter(
        video_path,
        output_path,
        f"zoompan=z=1.03:x='(iw-iw/zoom)/2+{amplitude}*sin(20*PI*on/{max(duration, 0.1)})':y='(ih-ih/zoom)/2'",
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
    angle = max(strength, 0.5)
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "base"),
            f"[base]rotate=PI*{angle}/180*sin(2*PI*t/{max(duration, 0.1)}):fillcolor=black@0.0[vout]",
        ]
    )
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[video_path],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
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
    radius = max(int(strength), 1)
    duration_value = max(duration, 0.1)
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
    )


def punch_in_cut(
    video_path: Path,
    output_path: Path,
    *,
    punch_at: float = 2.0,
    punch_duration: float = 0.45,
    peak_zoom: float = 1.22,
    spec: VideoSpec | None = None,
) -> Path:
    """Apply a modern punch-in zoom cut at a specific timestamp (pattern interrupt)."""
    video_spec = spec or DEFAULT_SPEC
    start_frame = max(int(punch_at * video_spec.fps), 0)
    span = max(int(punch_duration * video_spec.fps), 1)
    end_frame = start_frame + span
    zoom_delta = max(peak_zoom - 1.0, 0.05)
    z_expr = (
        f"if(between(on,{start_frame},{end_frame}),"
        f"1+{zoom_delta}*sin(PI*(on-{start_frame})/{span}),1)"
    )
    return _animated_filter(
        video_path,
        output_path,
        f"zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
        spec=spec,
    )


def punch_out_cut(
    video_path: Path,
    output_path: Path,
    *,
    punch_at: float = 2.0,
    punch_duration: float = 0.45,
    start_zoom: float = 1.22,
    spec: VideoSpec | None = None,
) -> Path:
    """Apply a punch-out zoom cut that eases back to normal scale."""
    video_spec = spec or DEFAULT_SPEC
    start_frame = max(int(punch_at * video_spec.fps), 0)
    span = max(int(punch_duration * video_spec.fps), 1)
    end_frame = start_frame + span
    zoom_delta = max(start_zoom - 1.0, 0.05)
    z_expr = (
        f"if(between(on,{start_frame},{end_frame}),"
        f"1+{zoom_delta}*sin(PI*(1-(on-{start_frame})/{span})),1)"
    )
    return _animated_filter(
        video_path,
        output_path,
        f"zoompan=z='{z_expr}':x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'",
        spec=spec,
    )


def ken_burns_reveal(
    video_path: Path,
    output_path: Path,
    *,
    duration: float | None = None,
    zoom_end: float = 1.12,
    spec: VideoSpec | None = None,
) -> Path:
    """Slow Ken Burns zoom used in modern explainers and b-roll."""
    video_spec = spec or DEFAULT_SPEC
    clip_duration = duration or get_media_duration(video_path)
    total_frames = max(int(clip_duration * video_spec.fps), 1)
    zoom_delta = max(zoom_end - 1.0, 0.02)
    return _animated_filter(
        video_path,
        output_path,
        (
            f"zoompan=z='min({zoom_end},1+{zoom_delta}*on/{total_frames})':"
            f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)'"
        ),
        spec=spec,
    )
