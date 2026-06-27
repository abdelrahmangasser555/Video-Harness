"""Overlay composition utilities."""

from __future__ import annotations

from pathlib import Path

from core.composition.ffmpeg_comp import (
    DEFAULT_SPEC,
    drawtext_escape,
    encode_with_filter,
    ensure_parent,
    overlay_stream,
    scale_video_filter,
)
from core.models.composition import PositionName, VideoSpec


def overlay_video(
    base_video: Path,
    overlay_video: Path,
    position: str,
    scale: float,
    opacity: float,
    start_time: float,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Overlay a video on top of a base video."""
    return overlay_stream(
        base_video,
        overlay_video,
        output_path=output_path,
        position=position,  # type: ignore[arg-type]
        scale=scale,
        opacity=opacity,
        start_time=start_time,
        duration=duration,
        is_image=False,
        spec=spec,
    )


def overlay_image(
    base_video: Path,
    image_path: Path,
    position: str,
    scale: float,
    opacity: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Overlay a still image on top of a base video."""
    return overlay_stream(
        base_video,
        image_path,
        output_path=output_path,
        position=position,  # type: ignore[arg-type]
        scale=scale,
        opacity=opacity,
        start_time=0.0,
        duration=None,
        is_image=True,
        spec=spec,
    )


def overlay_text(
    base_video: Path,
    text: str,
    font: str,
    font_size: int,
    color: str,
    position: str,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Draw text on top of a base video."""
    video_spec = spec or DEFAULT_SPEC
    output = ensure_parent(output_path)
    x_expr, y_expr = _text_position(position, video_spec.width, video_spec.height)
    safe_text = drawtext_escape(text)
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "base"),
            (
                f"[base]drawtext=font='{font}':text='{safe_text}':"
                f"fontcolor={color}:fontsize={font_size}:x={x_expr}:y={y_expr}[vout]"
            ),
        ]
    )
    encode_with_filter(
        output,
        inputs=[base_video],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
    )
    return output


def overlay_logo(
    base_video: Path,
    logo_path: Path,
    position: str,
    scale: float,
    opacity: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Overlay a logo image on a base video."""
    return overlay_image(
        base_video,
        logo_path,
        position=position,
        scale=scale,
        opacity=opacity,
        output_path=output_path,
        spec=spec,
    )


def overlay_branding(
    base_video: Path,
    logo_path: Path,
    primary_color: str,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Apply a simple branding package with logo and color strip."""
    video_spec = spec or DEFAULT_SPEC
    output = ensure_parent(output_path)
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "base"),
            f"[base]drawbox=x=0:y=0:w=iw:h=12:color={primary_color}@0.9:t=fill[branded]",
            "[1:v]scale=180:-1,format=rgba,colorchannelmixer=aa=0.95[logo]",
            "[branded][logo]overlay=40:40[vout]",
        ]
    )
    encode_with_filter(
        output,
        inputs=[base_video, logo_path],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
    )
    return output


def overlay_scene(
    base_video: Path,
    scene_video: Path,
    position: str,
    scale: float,
    opacity: float,
    start_time: float,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Overlay a rendered scene clip onto a base video."""
    return overlay_video(
        base_video,
        scene_video,
        position=position,
        scale=scale,
        opacity=opacity,
        start_time=start_time,
        duration=duration,
        output_path=output_path,
        spec=spec,
    )


def overlay_animation(
    base_video: Path,
    animation_video: Path,
    position: str,
    scale: float,
    opacity: float,
    start_time: float,
    duration: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Overlay an animation clip onto a base video."""
    return overlay_video(
        base_video,
        animation_video,
        position=position,
        scale=scale,
        opacity=opacity,
        start_time=start_time,
        duration=duration,
        output_path=output_path,
        spec=spec,
    )


def _text_position(position: str, width: int, height: int) -> tuple[str, str]:
    mapping: dict[str, tuple[str, str]] = {
        "top_left": ("40", "80"),
        "top_right": (f"w-tw-40", "80"),
        "bottom_left": ("40", f"h-th-80"),
        "bottom_right": (f"w-tw-40", f"h-th-80"),
        "center": ("(w-tw)/2", "(h-th)/2"),
        "top_center": ("(w-tw)/2", "80"),
        "bottom_center": ("(w-tw)/2", f"h-th-80"),
    }
    return mapping.get(position, mapping["center"])
