"""Timed video hooks — pattern interrupts at specific seconds."""

from __future__ import annotations

from pathlib import Path

from core.composition.ffmpeg_comp import (
    DEFAULT_SPEC,
    encode_with_filter,
    ensure_parent,
    get_media_duration,
    scale_video_filter,
)
from core.models.composition import VideoHook, VideoSpec

_ZOOM_HOOKS = {
    "punch_in",
    "crash_zoom",
    "punch_out",
    "slow_push",
    "double_punch",
    "zoom_pulse",
}
_MOTION_HOOKS = {"shake", "whip_shake"}


def apply_hook(
    video_path: Path,
    hook: VideoHook,
    output_path: Path,
    *,
    spec: VideoSpec | None = None,
) -> Path:
    """Apply a single timed hook to a video."""
    return apply_hooks(video_path, [hook], output_path, spec=spec)


def apply_hooks(
    video_path: Path,
    hooks: list[VideoHook],
    output_path: Path,
    *,
    spec: VideoSpec | None = None,
) -> Path:
    """Apply multiple timed hooks across one video in a single pass."""
    if not hooks:
        raise ValueError("hooks must not be empty")
    video_spec = spec or DEFAULT_SPEC
    duration = get_media_duration(video_path)
    total_frames = max(int(duration * video_spec.fps), 1)

    zoom_hooks = [hook for hook in hooks if hook.hook_type in _ZOOM_HOOKS]
    motion_hooks = [hook for hook in hooks if hook.hook_type in _MOTION_HOOKS]
    flash_hooks = [hook for hook in hooks if hook.hook_type == "flash"]

    z_expr = _build_zoom_expression(zoom_hooks, total_frames, video_spec.fps)
    x_expr, y_expr = _build_motion_expressions(motion_hooks, total_frames, video_spec.fps)

    filter_parts = [
        scale_video_filter("0:v", video_spec, "base"),
        (
            f"[base]zoompan=z='{z_expr}':x='{x_expr}':y='{y_expr}':"
            f"d=1:s={video_spec.width}x{video_spec.height}:fps={video_spec.fps}[zoomed]"
        ),
    ]
    current_label = "zoomed"

    for index, hook in enumerate(flash_hooks):
        start = hook.at_seconds
        end = hook.at_seconds + hook.duration
        flash_alpha = min(max(hook.intensity - 1.0, 0.15), 0.85)
        next_label = f"flash{index}"
        filter_parts.append(
            f"color=c=white:s={video_spec.width}x{video_spec.height}:r={video_spec.fps},"
            f"format=rgba,colorchannelmixer=aa={flash_alpha}[flash{index}src]"
        )
        filter_parts.append(
            f"[{current_label}][flash{index}src]overlay=0:0:"
            f"enable='between(t,{start:.3f},{end:.3f})'[{next_label}]"
        )
        current_label = next_label

    filter_parts.append(f"[{current_label}]null[vout]")
    maps = ["[vout]", "0:a?"]

    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[video_path],
        filter_complex=";".join(filter_parts),
        map_targets=maps,
        spec=video_spec,
        duration=duration,
    )


def _frame_window(hook: VideoHook, fps: int) -> tuple[int, int]:
    start = max(int(hook.at_seconds * fps), 0)
    span = max(int(hook.duration * fps), 1)
    return start, start + span


def _build_zoom_expression(hooks: list[VideoHook], total_frames: int, fps: int) -> str:
    """Combine zoom hooks into one zoompan z expression."""
    if not hooks:
        return "1"
    deltas: list[str] = []
    for hook in hooks:
        start, end = _frame_window(hook, fps)
        span = max(end - start, 1)
        peak = max(hook.intensity - 1.0, 0.08)
        if hook.hook_type == "punch_in":
            deltas.append(
                f"if(between(on,{start},{end}),{peak:.4f}*sin(PI*(on-{start})/{span}),0)"
            )
        elif hook.hook_type == "crash_zoom":
            crash_peak = peak + 0.15
            deltas.append(
                f"if(between(on,{start},{end}),{crash_peak:.4f}*pow(sin(PI*(on-{start})/{span}),0.55),0)"
            )
        elif hook.hook_type == "punch_out":
            deltas.append(
                f"if(between(on,{start},{end}),{peak:.4f}*sin(PI*(1-(on-{start})/{span})),0)"
            )
        elif hook.hook_type == "slow_push":
            deltas.append(
                f"if(between(on,{start},{end}),{peak:.4f}*((on-{start})/{span}),0)"
            )
        elif hook.hook_type == "double_punch":
            half = max(span // 2, 1)
            mid = start + half
            deltas.append(
                f"if(between(on,{start},{mid}),{peak:.4f}*sin(PI*(on-{start})/{half}),"
                f"if(between(on,{mid},{end}),{peak:.4f}*sin(PI*(on-{mid})/{half}),0))"
            )
        elif hook.hook_type == "zoom_pulse":
            deltas.append(
                f"if(between(on,{start},{end}),{peak:.4f}*abs(sin(2*PI*(on-{start})/{span})),0)"
            )
    if not deltas:
        return "1"
    return f"1+{'+'.join(deltas)}"


def _build_motion_expressions(
    hooks: list[VideoHook],
    total_frames: int,
    fps: int,
) -> tuple[str, str]:
    """Build x/y pan expressions for shake-style hooks."""
    if not hooks:
        return "iw/2-(iw/zoom/2)", "ih/2-(ih/zoom/2)"
    x_offsets: list[str] = []
    y_offsets: list[str] = []
    for hook in hooks:
        start, end = _frame_window(hook, fps)
        span = max(end - start, 1)
        strength = hook.shake_strength
        if hook.hook_type == "shake":
            x_offsets.append(
                f"if(between(on,{start},{end}),{strength}*sin(20*PI*(on-{start})/{span}),0)"
            )
        elif hook.hook_type == "whip_shake":
            whip = strength * 1.6
            x_offsets.append(
                f"if(between(on,{start},{end}),{whip}*sin(8*PI*(on-{start})/{span}),0)"
            )
            y_offsets.append(
                f"if(between(on,{start},{end}),{strength * 0.35}*cos(12*PI*(on-{start})/{span}),0)"
            )
    x_expr = "iw/2-(iw/zoom/2)"
    y_expr = "ih/2-(ih/zoom/2)"
    if x_offsets:
        x_expr = f"iw/2-(iw/zoom/2)+{'+'.join(x_offsets)}"
    if y_offsets:
        y_expr = f"ih/2-(ih/zoom/2)+{'+'.join(y_offsets)}"
    return x_expr, y_expr
