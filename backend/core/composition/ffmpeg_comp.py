"""Shared FFmpeg helpers for composition utilities."""

from __future__ import annotations

import json
import math
import subprocess
from pathlib import Path

from core.media.ffmpeg_utils import probe_media, require_ffmpeg, require_ffprobe, run_ffmpeg
from core.models.composition import PositionName, VideoSpec

DEFAULT_SPEC = VideoSpec()


def ensure_parent(path: Path) -> Path:
    """Create parent directories and return the resolved output path."""
    resolved = path.resolve()
    resolved.parent.mkdir(parents=True, exist_ok=True)
    return resolved


def get_media_duration(path: Path) -> float:
    """Return media duration in seconds."""
    probe = probe_media(path)
    return float(probe.get("format", {}).get("duration", 0.0) or 0.0)


def has_audio_stream(path: Path) -> bool:
    """Return True when the media file contains an audio stream."""
    probe = probe_media(path)
    return any(stream.get("codec_type") == "audio" for stream in probe.get("streams", []))


def has_video_stream(path: Path) -> bool:
    """Return True when the media file contains a video stream."""
    probe = probe_media(path)
    return any(stream.get("codec_type") == "video" for stream in probe.get("streams", []))


def get_video_dimensions(path: Path) -> tuple[int, int]:
    """Return the width and height of the first video stream."""
    probe = probe_media(path)
    video_stream = next(
        (stream for stream in probe.get("streams", []) if stream.get("codec_type") == "video"),
        None,
    )
    if video_stream is None:
        raise ValueError(f"no video stream found in {path}")
    return int(video_stream.get("width", 0)), int(video_stream.get("height", 0))


def compute_fit_dimensions(
    source_width: int,
    source_height: int,
    canvas_width: int,
    canvas_height: int,
    scale_fraction: float,
) -> tuple[int, int]:
    """Fit ``source`` inside a canvas box while preserving aspect ratio.

    ``scale_fraction`` is applied to the canvas (e.g. 0.28 → pip uses at most
    28% of the canvas width and height).
    """
    if source_width <= 0 or source_height <= 0:
        raise ValueError("source dimensions must be positive")
    max_width = max(16, int(canvas_width * scale_fraction))
    max_height = max(16, int(canvas_height * scale_fraction))
    source_aspect = source_width / source_height
    box_aspect = max_width / max_height
    if source_aspect >= box_aspect:
        width = max_width
        height = max(16, int(max_width / source_aspect))
    else:
        height = max_height
        width = max(16, int(max_height * source_aspect))
    return width, height


def scale_preserve_aspect_filter(
    input_label: str,
    source_width: int,
    source_height: int,
    canvas_width: int,
    canvas_height: int,
    scale_fraction: float,
    output_label: str,
) -> str:
    """Scale a stream to fit inside a box without stretching."""
    fit_width, fit_height = compute_fit_dimensions(
        source_width,
        source_height,
        canvas_width,
        canvas_height,
        scale_fraction,
    )
    return (
        f"[{input_label}]scale={fit_width}:{fit_height}:"
        f"force_original_aspect_ratio=decrease,setsar=1[{output_label}]"
    )


def pip_corner_coordinates(
    position: PositionName,
    *,
    pip_width: int,
    pip_height: int,
    margin: int = 40,
) -> tuple[str, str]:
    """Return static overlay expressions for a pip window of known size."""
    mapping: dict[PositionName, tuple[str, str]] = {
        "top_left": (str(margin), str(margin)),
        "top_right": (f"main_w-{pip_width + margin}", str(margin)),
        "bottom_left": (str(margin), f"main_h-{pip_height + margin}"),
        "bottom_right": (f"main_w-{pip_width + margin}", f"main_h-{pip_height + margin}"),
        "center": (f"(main_w-{pip_width})/2", f"(main_h-{pip_height})/2"),
        "top_center": (f"(main_w-{pip_width})/2", str(margin)),
        "bottom_center": (f"(main_w-{pip_width})/2", f"main_h-{pip_height + margin}"),
    }
    return mapping[position]


def position_coordinates(
    position: PositionName,
    *,
    width: int,
    height: int,
    overlay_width: int,
    overlay_height: int,
) -> tuple[str, str]:
    """Return FFmpeg overlay x/y expressions for a named position."""
    margin = 40
    positions: dict[PositionName, tuple[str, str]] = {
        "top_left": (str(margin), str(margin)),
        "top_right": (f"main_w-overlay_w-{margin}", str(margin)),
        "bottom_left": (str(margin), f"main_h-overlay_h-{margin}"),
        "bottom_right": (f"main_w-overlay_w-{margin}", f"main_h-overlay_h-{margin}"),
        "center": ("(main_w-overlay_w)/2", "(main_h-overlay_h)/2"),
        "top_center": ("(main_w-overlay_w)/2", str(margin)),
        "bottom_center": ("(main_w-overlay_w)/2", f"main_h-overlay_h-{margin}"),
    }
    return positions[position]


def encode_with_filter(
    output_path: Path,
    *,
    inputs: list[Path],
    filter_complex: str,
    map_targets: list[str],
    spec: VideoSpec | None = None,
    duration: float | None = None,
    extra_args: list[str] | None = None,
) -> Path:
    """Run FFmpeg with a filter graph and write ``output_path``."""
    video_spec = spec or DEFAULT_SPEC
    output = ensure_parent(output_path)
    args: list[str] = ["-y"]
    for media_input in inputs:
        args.extend(["-i", str(media_input.resolve())])
    args.extend(["-filter_complex", filter_complex])
    for target in map_targets:
        args.extend(["-map", target])
    args.extend(
        [
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "18",
            "-r",
            str(video_spec.fps),
            "-pix_fmt",
            "yuv420p",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
        ]
    )
    if duration is not None:
        args.extend(["-t", f"{duration:.3f}"])
    if extra_args:
        args.extend(extra_args)
    args.append(str(output))
    run_ffmpeg(args)
    return output


def scale_video_filter(input_label: str, spec: VideoSpec, output_label: str) -> str:
    """Scale and pad a video stream to the target specification."""
    return (
        f"[{input_label}]scale={spec.width}:{spec.height}:"
        f"force_original_aspect_ratio=decrease,"
        f"pad={spec.width}:{spec.height}:(ow-iw)/2:(oh-ih)/2,"
        f"setsar=1,fps={spec.fps}[{output_label}]"
    )


def xfade_map(name: str) -> str:
    """Map friendly transition names to FFmpeg xfade transition identifiers."""
    mapping = {
        "fade": "fade",
        "crossfade": "fade",
        "slide_up": "slideup",
        "slide_down": "slidedown",
        "slide_left": "slideleft",
        "slide_right": "slideright",
        "zoom": "zoomin",
        "blur": "hblur",
        "wipe": "wipeleft",
        "camera_switch": "fadefast",
        "smooth": "fade",
        "dramatic": "zoomin",
        "whip": "slideleft",
        "dissolve": "dissolve",
        "distance": "distance",
    }
    return mapping[name]


def run_xfade_transition(
    video_a: Path,
    video_b: Path,
    *,
    transition: str,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
    easing: str = "in_out_cubic",
    audio_curve: str = "exp",
) -> Path:
    """Join two videos with an FFmpeg xfade transition and smooth easing."""
    video_spec = spec or DEFAULT_SPEC
    output = ensure_parent(output_path)
    duration_a = get_media_duration(video_a)
    offset = max(duration_a - duration, 0.0)
    filter_parts = [
        scale_video_filter("0:v", video_spec, "va"),
        scale_video_filter("1:v", video_spec, "vb"),
        (
            f"[va][vb]xfade=transition={transition}:duration={duration}:"
            f"offset={offset}:easing={easing}[vout]"
        ),
    ]
    if has_audio_stream(video_a) and has_audio_stream(video_b):
        filter_parts.append(
            f"[0:a][1:a]acrossfade=d={duration}:c1={audio_curve}:c2={audio_curve}[aout]"
        )
        maps = ["[vout]", "[aout]"]
    elif has_audio_stream(video_a):
        maps = ["[vout]", "0:a"]
    elif has_audio_stream(video_b):
        maps = ["[vout]", "1:a"]
    else:
        maps = ["[vout]"]
    try:
        encode_with_filter(
            output,
            inputs=[video_a, video_b],
            filter_complex=";".join(filter_parts),
            map_targets=maps,
            spec=video_spec,
        )
    except RuntimeError:
        filter_parts[2] = (
            f"[va][vb]xfade=transition={transition}:duration={duration}:offset={offset}[vout]"
        )
        encode_with_filter(
            output,
            inputs=[video_a, video_b],
            filter_complex=";".join(filter_parts),
            map_targets=maps,
            spec=video_spec,
        )
    return output


def overlay_stream(
    base_video: Path,
    overlay_source: Path,
    *,
    output_path: Path,
    position: PositionName = "bottom_right",
    scale: float = 1.0,
    opacity: float = 1.0,
    start_time: float = 0.0,
    duration: float | None = None,
    is_image: bool = False,
    spec: VideoSpec | None = None,
) -> Path:
    """Overlay a video or image on top of a base video."""
    video_spec = spec or DEFAULT_SPEC
    output = ensure_parent(output_path)
    base_duration = get_media_duration(base_video)
    overlay_duration = duration or base_duration
    end_time = min(base_duration, start_time + overlay_duration)

    if is_image:
        overlay_width = max(16, int(video_spec.width * scale))
        overlay_height = max(16, int(video_spec.height * scale))
    else:
        source_width, source_height = get_video_dimensions(overlay_source)
        overlay_width, overlay_height = compute_fit_dimensions(
            source_width,
            source_height,
            video_spec.width,
            video_spec.height,
            scale,
        )

    x_expr, y_expr = pip_corner_coordinates(
        position,
        pip_width=overlay_width,
        pip_height=overlay_height,
    )
    enable_expr = f"between(t,{start_time},{end_time})"
    if is_image:
        overlay_chain = (
            f"[1:v]scale={overlay_width}:{overlay_height},format=rgba,"
            f"colorchannelmixer=aa={opacity}[ov]"
        )
    else:
        overlay_chain = (
            f"[1:v]scale={overlay_width}:{overlay_height}:force_original_aspect_ratio=decrease,"
            f"format=rgba,colorchannelmixer=aa={opacity},setpts=PTS+{start_time}/TB[ov]"
        )
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "base"),
            overlay_chain,
            f"[base][ov]overlay={x_expr}:{y_expr}:enable='{enable_expr}'[vout]",
        ]
    )
    encode_with_filter(
        output,
        inputs=[base_video, overlay_source],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
    )
    return output


def drawtext_escape(text: str) -> str:
    """Escape text for FFmpeg drawtext."""
    escaped = text.replace("\\", "\\\\")
    escaped = escaped.replace(":", "\\:")
    escaped = escaped.replace("'", "\\'")
    return escaped


def concat_videos(video_paths: list[Path], output_path: Path, spec: VideoSpec | None = None) -> Path:
    """Concatenate videos with re-encoding to a uniform specification."""
    if not video_paths:
        raise ValueError("video_paths must not be empty")
    if len(video_paths) == 1:
        output = ensure_parent(output_path)
        run_ffmpeg(
            [
                "-y",
                "-i",
                str(video_paths[0].resolve()),
                "-c",
                "copy",
                str(output),
            ]
        )
        return output

    video_spec = spec or DEFAULT_SPEC
    filter_parts: list[str] = []
    for index in range(len(video_paths)):
        filter_parts.append(scale_video_filter(f"{index}:v", video_spec, f"v{index}"))
    concat_inputs = "".join(f"[v{index}]" for index in range(len(video_paths)))
    filter_parts.append(f"{concat_inputs}concat=n={len(video_paths)}:v=1:a=0[vout]")
    # audio handled separately if needed
    audio_inputs = [index for index, path in enumerate(video_paths) if has_audio_stream(path)]
    maps = ["[vout]"]
    if audio_inputs:
        audio_concat = "".join(f"[{index}:a]" for index in audio_inputs)
        filter_parts.append(f"{audio_concat}concat=n={len(audio_inputs)}:v=0:a=1[aout]")
        maps.append("[aout]")
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=video_paths,
        filter_complex=";".join(filter_parts),
        map_targets=maps,
        spec=video_spec,
    )


def copy_stream_if_exists(source: Path, output_path: Path) -> Path:
    """Copy a media file when no processing is required."""
    output = ensure_parent(output_path)
    run_ffmpeg(["-y", "-i", str(source.resolve()), "-c", "copy", str(output)])
    return output
