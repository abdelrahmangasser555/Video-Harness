"""Visual effect utilities."""

from __future__ import annotations

from pathlib import Path

from core.composition.ffmpeg_comp import (
    DEFAULT_SPEC,
    encode_with_filter,
    ensure_parent,
    scale_video_filter,
)
from core.models.composition import VideoSpec


def blur_background(
    video_path: Path,
    blur_strength: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Blur the video background while keeping the center subject sharp."""
    video_spec = spec or DEFAULT_SPEC
    radius = max(int(blur_strength), 1)
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "base"),
            f"[base]split[sharp][blursrc]",
            f"[blursrc]gblur=sigma={radius}[blurred]",
            "[blurred][sharp]overlay=(W-w)/2:(H-h)/2[vout]",
        ]
    )
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[video_path],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
    )


def darken_background(
    video_path: Path,
    amount: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Darken the video using a brightness filter."""
    video_spec = spec or DEFAULT_SPEC
    brightness = max(min(-amount, 0.0), -1.0)
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "base"),
            f"[base]eq=brightness={brightness}[vout]",
        ]
    )
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[video_path],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
    )


def glow(
    video_path: Path,
    intensity: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Apply a soft glow effect."""
    video_spec = spec or DEFAULT_SPEC
    sigma = max(intensity, 0.1)
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "base"),
            f"[base]split[a][b]",
            f"[b]gblur=sigma={sigma}[glow]",
            "[a][glow]blend=all_mode=screen:all_opacity=0.35[vout]",
        ]
    )
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[video_path],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
    )


def vignette(
    video_path: Path,
    strength: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Apply a vignette around the frame edges."""
    video_spec = spec or DEFAULT_SPEC
    angle = max(min(strength, 1.0), 0.1)
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "base"),
            f"[base]vignette=angle={angle}:mode=forward[vout]",
        ]
    )
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[video_path],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
    )


def shadow(
    video_path: Path,
    offset_x: int,
    offset_y: int,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Add a drop shadow behind the video frame."""
    video_spec = spec or DEFAULT_SPEC
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "base"),
            "[base]format=rgba,split[fg][alpha]",
            "[alpha]alphaextract,geq=lum='p(X,Y)*0.4'[shadow]",
            f"[shadow]gblur=sigma=8[shadowblur]",
            f"color=c=black:s={video_spec.width}x{video_spec.height}[bg]",
            f"[bg][shadowblur]overlay={offset_x}:{offset_y}[withshadow]",
            "[withshadow][fg]overlay=0:0[vout]",
        ]
    )
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[video_path],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
    )


def background_gradient(
    video_path: Path,
    color_a: str,
    color_b: str,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Composite a video over a vertical gradient background."""
    video_spec = spec or DEFAULT_SPEC
    filter_complex = ";".join(
        [
            f"color=c={color_a}:s={video_spec.width}x{video_spec.height}:d=1[top]",
            f"color=c={color_b}:s={video_spec.width}x{video_spec.height}:d=1[bottom]",
            "[top][bottom]vstack[gradient]",
            scale_video_filter("0:v", video_spec, "fg"),
            "[gradient][fg]overlay=(W-w)/2:(H-h)/2[vout]",
        ]
    )
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[video_path],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
    )


def chroma_key(
    video_path: Path,
    key_color: str,
    similarity: float,
    output_path: Path,
    spec: VideoSpec | None = None,
) -> Path:
    """Remove a solid color background using chroma keying."""
    video_spec = spec or DEFAULT_SPEC
    blend = max(min(similarity, 1.0), 0.01)
    filter_complex = ";".join(
        [
            scale_video_filter("0:v", video_spec, "base"),
            f"[base]colorkey={key_color}:{blend}:0.1,format=yuva420p[vout]",
        ]
    )
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[video_path],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=video_spec,
        extra_args=["-pix_fmt", "yuva420p"],
    )
