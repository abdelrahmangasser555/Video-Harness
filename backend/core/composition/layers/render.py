"""Layer rendering implementation."""

from __future__ import annotations

from pathlib import Path

from core.composition.ffmpeg_comp import DEFAULT_SPEC, ensure_parent, get_media_duration
from core.composition.overlays.overlays import overlay_image, overlay_text, overlay_video
from core.media.ffmpeg_utils import run_ffmpeg
from core.models.composition import Layer, VideoSpec


def render_layers(
    layers: list[Layer],
    output_path: Path,
    *,
    base_video: Path | None = None,
    spec: VideoSpec | None = None,
) -> Path:
    """Render an ordered layer stack into a single video."""
    video_spec = spec or DEFAULT_SPEC
    visible_layers = [layer for layer in layers if layer.visible]
    if not visible_layers:
        raise ValueError("at least one visible layer is required")

    background_layer = next((layer for layer in visible_layers if layer.type == "background"), None)
    current_video = base_video
    if current_video is None:
        if background_layer and background_layer.source:
            current_video = background_layer.source
        else:
            duration = _stack_duration(visible_layers)
            current_video = _generate_fallback_background(
                output_path.parent / ".layer_background.mp4",
                duration=duration,
                spec=video_spec,
            )

    working = current_video.resolve()
    overlay_layers = [
        layer
        for layer in visible_layers
        if layer.type != "background" or (layer.source is not None and layer.source.resolve() != working)
    ]

    for index, layer in enumerate(overlay_layers):
        if not layer.visible:
            continue
        target = output_path.parent / f".layer_{layer.id}_{index}.mp4"
        if layer.type in {"video", "overlay", "animation"} and layer.source is not None:
            working = overlay_video(
                working,
                layer.source,
                position=layer.position,
                scale=layer.scale,
                opacity=layer.opacity,
                start_time=layer.start_time,
                duration=layer.duration or get_media_duration(working),
                output_path=target,
                spec=video_spec,
            )
        elif layer.type in {"image", "logo"} and layer.source is not None:
            working = overlay_image(
                working,
                layer.source,
                position=layer.position,
                scale=layer.scale,
                opacity=layer.opacity,
                output_path=target,
                spec=video_spec,
            )
        elif layer.type == "text":
            working = overlay_text(
                working,
                text=str(layer.metadata.get("text", layer.id)),
                font=str(layer.metadata.get("font", "Arial")),
                font_size=int(layer.metadata.get("font_size", 48)),
                color=str(layer.metadata.get("color", "white")),
                position=layer.position,
                output_path=target,
                spec=video_spec,
            )

    output = ensure_parent(output_path)
    run_ffmpeg(["-y", "-i", str(working), "-c", "copy", str(output)])
    return output


def _stack_duration(layers: list[Layer]) -> float:
    max_end = 5.0
    for layer in layers:
        if layer.duration is not None:
            max_end = max(max_end, layer.start_time + layer.duration)
    return max_end


def _generate_fallback_background(output_path: Path, *, duration: float, spec: VideoSpec) -> Path:
    """Create a neutral solid-color background clip."""
    output = ensure_parent(output_path)
    run_ffmpeg(
        [
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=c=0x111827:s={spec.width}x{spec.height}:r={spec.fps}",
            "-t",
            f"{duration:.3f}",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "20",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(output),
        ]
    )
    return output
