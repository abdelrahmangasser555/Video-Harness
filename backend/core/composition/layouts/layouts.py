"""Layout composition utilities."""

from __future__ import annotations

from pathlib import Path

from core.composition.ffmpeg_comp import (
    DEFAULT_SPEC,
    compute_fit_dimensions,
    encode_with_filter,
    ensure_parent,
    get_video_dimensions,
    has_audio_stream,
    pip_corner_coordinates,
    scale_video_filter,
)
from core.models.composition import VideoSpec


def picture_in_picture(
    main_video: Path,
    secondary_video: Path,
    position: str,
    scale: float,
    output_path: Path,
    spec: VideoSpec | None = None,
    *,
    audio_from: str = "main",
) -> Path:
    """Place a secondary video over the main video, preserving aspect ratio."""
    video_spec = spec or DEFAULT_SPEC
    source_width, source_height = get_video_dimensions(secondary_video)
    pip_width, pip_height = compute_fit_dimensions(
        source_width,
        source_height,
        video_spec.width,
        video_spec.height,
        scale,
    )
    x_expr, y_expr = pip_corner_coordinates(
        position,  # type: ignore[arg-type]
        pip_width=pip_width,
        pip_height=pip_height,
    )
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "main"),
            (
                f"[1:v]scale={pip_width}:{pip_height}:"
                f"force_original_aspect_ratio=decrease,setsar=1,fps={video_spec.fps}[pip]"
            ),
            f"[main][pip]overlay={x_expr}:{y_expr}[vout]",
        ]
    )
    maps = ["[vout]"]
    if audio_from == "main" and has_audio_stream(main_video):
        maps.append("0:a")
    elif audio_from == "secondary" and has_audio_stream(secondary_video):
        maps.append("1:a")
    elif has_audio_stream(main_video):
        maps.append("0:a")
    elif has_audio_stream(secondary_video):
        maps.append("1:a")

    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[main_video, secondary_video],
        filter_complex=filter_complex,
        map_targets=maps,
        spec=video_spec,
    )


def split_screen(
    left_video: Path,
    right_video: Path,
    output_path: Path,
    spec: VideoSpec | None = None,
    *,
    audio_from: str = "right",
) -> Path:
    """Render a left/right split-screen layout with letterboxed sides."""
    video_spec = spec or DEFAULT_SPEC
    half_width = video_spec.width // 2
    filter_complex = ";".join(
        [
            (
                f"[0:v]scale={half_width}:{video_spec.height}:"
                f"force_original_aspect_ratio=decrease,"
                f"pad={half_width}:{video_spec.height}:(ow-iw)/2:(oh-ih)/2,setsar=1[left]"
            ),
            (
                f"[1:v]scale={half_width}:{video_spec.height}:"
                f"force_original_aspect_ratio=decrease,"
                f"pad={half_width}:{video_spec.height}:(ow-iw)/2:(oh-ih)/2,setsar=1[right]"
            ),
            f"[left][right]hstack=inputs=2,setsar=1,fps={video_spec.fps}[vout]",
        ]
    )
    maps = ["[vout]"]
    if audio_from == "left" and has_audio_stream(left_video):
        maps.append("0:a")
    elif audio_from == "right" and has_audio_stream(right_video):
        maps.append("1:a")
    elif has_audio_stream(right_video):
        maps.append("1:a")
    elif has_audio_stream(left_video):
        maps.append("0:a")

    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[left_video, right_video],
        filter_complex=filter_complex,
        map_targets=maps,
        spec=video_spec,
    )


def headshot_bottom(
    main_video: Path,
    headshot_video: Path,
    scale: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Place a headshot window along the bottom edge."""
    return picture_in_picture(
        main_video,
        headshot_video,
        position="bottom_center",
        scale=scale,
        output_path=output_path,
        spec=spec,
    )


def headshot_top(
    main_video: Path,
    headshot_video: Path,
    scale: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Place a headshot window along the top edge."""
    return picture_in_picture(
        main_video,
        headshot_video,
        position="top_center",
        scale=scale,
        output_path=output_path,
        spec=spec,
    )


def headshot_left(
    main_video: Path,
    headshot_video: Path,
    scale: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Place a headshot window on the left side."""
    return picture_in_picture(
        main_video,
        headshot_video,
        position="top_left",
        scale=scale,
        output_path=output_path,
        spec=spec,
    )


def headshot_right(
    main_video: Path,
    headshot_video: Path,
    scale: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Place a headshot window on the right side."""
    return picture_in_picture(
        main_video,
        headshot_video,
        position="top_right",
        scale=scale,
        output_path=output_path,
        spec=spec,
    )


def floating_window(
    main_video: Path,
    secondary_video: Path,
    scale: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Render a floating secondary window with a soft border."""
    video_spec = spec or DEFAULT_SPEC
    source_width, source_height = get_video_dimensions(secondary_video)
    pip_width, pip_height = compute_fit_dimensions(
        source_width,
        source_height,
        video_spec.width,
        video_spec.height,
        scale,
    )
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "main"),
            (
                f"[1:v]scale={pip_width}:{pip_height}:force_original_aspect_ratio=decrease,"
                f"format=rgba,pad={pip_width + 20}:{pip_height + 20}:10:10:color=white@0.35[win]"
            ),
            "[main][win]overlay=(main_w-overlay_w)/2:(main_h-overlay_h)/2[vout]",
        ]
    )
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[main_video, secondary_video],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
    )


def safe_area_overlay(
    base_video: Path,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Draw a safe-area guide overlay for vertical video framing."""
    video_spec = spec or DEFAULT_SPEC
    margin_x = int(video_spec.width * 0.08)
    margin_y = int(video_spec.height * 0.08)
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "base"),
            (
                f"[base]drawbox=x={margin_x}:y={margin_y}:"
                f"w=iw-{margin_x * 2}:h=ih-{margin_y * 2}:"
                f"color=white@0.35:t=4[vout]"
            ),
        ]
    )
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[base_video],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
    )
