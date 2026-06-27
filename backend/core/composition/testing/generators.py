"""Synthetic media generators for composition tests."""

from __future__ import annotations

from pathlib import Path

from core.composition.ffmpeg_comp import DEFAULT_SPEC, ensure_parent
from core.composition.layers.layers import create_layer, merge_layers
from core.composition.overlays.overlays import overlay_image, overlay_logo, overlay_text
from core.composition.transitions.transitions import fade_transition
from core.media.ffmpeg_utils import run_ffmpeg
from core.models.composition import VideoSpec


def _lavfi_video(
    output_path: Path,
    *,
    filter_graph: str,
    duration: float,
    spec: VideoSpec | None = None,
    audio: bool = False,
) -> Path:
    """Render a synthetic video from an FFmpeg lavfi filter graph."""
    video_spec = spec or DEFAULT_SPEC
    output = ensure_parent(output_path)
    args: list[str] = [
        "-y",
        "-f",
        "lavfi",
        "-i",
        filter_graph,
    ]
    if audio:
        args.extend(
            [
                "-f",
                "lavfi",
                "-i",
                f"sine=frequency=440:duration={duration:.3f}",
            ]
        )
    args.extend(
        [
            "-t",
            f"{duration:.3f}",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "20",
            "-r",
            str(video_spec.fps),
            "-pix_fmt",
            "yuv420p",
        ]
    )
    if audio:
        args.extend(["-c:a", "aac", "-b:a", "128k", "-shortest"])
    args.extend(["-movflags", "+faststart", str(output)])
    run_ffmpeg(args)
    return output


def generate_test_video(
    output_path: Path,
    *,
    label: str = "Video A",
    color: str = "0x2563eb",
    duration: float = 5.0,
    spec: VideoSpec | None = None,
) -> Path:
    """Generate a labeled solid-color test video."""
    video_spec = spec or DEFAULT_SPEC
    safe_label = label.replace(":", "\\:").replace("'", "\\'")
    filter_graph = (
        f"color=c={color}:s={video_spec.width}x{video_spec.height}:r={video_spec.fps},"
        f"drawtext=font='Arial':text='{safe_label}':fontcolor=white:fontsize=72:"
        f"x=(w-tw)/2:y=(h-th)/2"
    )
    return _lavfi_video(output_path, filter_graph=filter_graph, duration=duration, spec=video_spec, audio=True)


def generate_test_text_video(
    output_path: Path,
    *,
    text: str = "HELLO WORLD",
    duration: float = 5.0,
    spec: VideoSpec | None = None,
) -> Path:
    """Generate a blue-background video with centered text."""
    video_spec = spec or DEFAULT_SPEC
    safe_text = text.replace(":", "\\:").replace("'", "\\'")
    filter_graph = (
        f"color=c=0x1d4ed8:s={video_spec.width}x{video_spec.height}:r={video_spec.fps},"
        f"drawtext=font='Arial':text='{safe_text}':fontcolor=white:fontsize=96:"
        f"x=(w-tw)/2:y=(h-th)/2"
    )
    return _lavfi_video(output_path, filter_graph=filter_graph, duration=duration, spec=video_spec, audio=True)


def generate_test_overlay(
    output_path: Path,
    *,
    duration: float = 3.0,
    spec: VideoSpec | None = None,
) -> Path:
    """Generate a transparent overlay with a moving rectangle."""
    video_spec = spec or DEFAULT_SPEC
    output = ensure_parent(output_path)
    run_ffmpeg(
        [
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=c=black@0.0:s={video_spec.width}x{video_spec.height}:r={video_spec.fps}",
            "-vf",
            (
                "format=rgba,"
                "drawbox=x='200+40*sin(2*PI*t)':y=800:w=220:h=180:"
                "color=red@0.7:t=fill"
            ),
            "-t",
            f"{duration:.3f}",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "20",
            "-pix_fmt",
            "yuva420p",
            "-movflags",
            "+faststart",
            str(output),
        ]
    )
    return output


def generate_test_logo(output_path: Path) -> Path:
    """Generate a simple PNG logo."""
    output = ensure_parent(output_path)
    run_ffmpeg(
        [
            "-y",
            "-f",
            "lavfi",
            "-i",
            "color=c=0x2563eb:s=320x320",
            "-frames:v",
            "1",
            str(output),
        ]
    )
    return output


def generate_test_audio(output_dir: Path) -> dict[str, Path]:
    """Generate beep, whoosh, tone, and music wav files."""
    output_dir = output_dir.resolve()
    output_dir.mkdir(parents=True, exist_ok=True)
    files = {
        "beep.wav": ("sine=frequency=880:duration=0.4", "0.4"),
        "whoosh.wav": ("anoisesrc=d=0.6:color=pink", "0.6"),
        "tone.wav": ("sine=frequency=523:duration=1.0", "1.0"),
        "music.wav": ("sine=frequency=220:duration=8.0", "8.0"),
    }
    generated: dict[str, Path] = {}
    for filename, (source, duration) in files.items():
        target = output_dir / filename
        run_ffmpeg(
            [
                "-y",
                "-f",
                "lavfi",
                "-i",
                source,
                "-t",
                duration,
                "-c:a",
                "pcm_s16le",
                str(target),
            ]
        )
        generated[filename] = target
    return generated


def generate_test_background(
    output_path: Path,
    *,
    duration: float = 5.0,
    spec: VideoSpec | None = None,
) -> Path:
    """Generate a neutral gradient background clip."""
    video_spec = spec or DEFAULT_SPEC
    filter_graph = (
        f"color=c=0x111827:s={video_spec.width}x{video_spec.height}:r={video_spec.fps},"
        "geq=r='r(X,Y)':g='g(X,Y)':b='b(X,Y)'"
    )
    return _lavfi_video(output_path, filter_graph=filter_graph, duration=duration, spec=video_spec)


def generate_wide_reveal_animation(
    output_path: Path,
    *,
    duration: float = 20.0,
    spec: VideoSpec | None = None,
    headline: str = "KEY INSIGHT",
    metric: str = "+148% Growth",
) -> Path:
    """Generate a wide 16:9 motion-graphic reveal for center-screen b-roll."""
    video_spec = spec or DEFAULT_SPEC
    output = ensure_parent(output_path)
    safe_headline = headline.replace(":", "\\:").replace("'", "\\'").replace("%", "\\%")
    safe_metric = metric.replace(":", "\\:").replace("'", "\\'").replace("%", "\\%")
    run_ffmpeg(
        [
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=c=0x0f172a:s={video_spec.width}x{video_spec.height}:r={video_spec.fps}",
            "-vf",
            (
                f"drawbox=x=140:y=360:w='min(1640,1640*min(t/2.2,1))':h=16:color=0x3b82f6:t=fill,"
                "drawbox=x=140:y=410:w='min(1280,1280*min(max(t-0.4,0)/2.4,1))':h=16:color=0x60a5fa:t=fill,"
                "drawbox=x=140:y=500:w='min(1040,1040*min(max(t-0.8,0)/3,1))':h=260:color=0x22c55e@0.32:t=fill,"
                "drawbox=x='140+920*min(max(t-1.2,0)/3,1)':y=540:w=90:h='min(200,200*min(max(t-1.2,0)/3,1))':color=0xfbbf24:t=fill,"
                f"drawtext=font='Arial':text='{safe_headline}':fontcolor=white:fontsize=72:"
                f"x=(w-tw)/2:y=120:alpha='if(lt(t,0.3),0,min((t-0.3)/1.4,1))',"
                f"drawtext=font='Arial':text='{safe_metric}':fontcolor=0xfbbf24:fontsize=108:"
                f"x=(w-tw)/2:y=230:alpha='if(lt(t,1.0),0,min((t-1.0)/1.8,1))',"
                f"zoompan=z='min(1.08,1+0.06*on/({max(int(duration * video_spec.fps), 1)}))':"
                f"x='iw/2-(iw/zoom/2)':y='ih/2-(ih/zoom/2)':d=1:"
                f"s={video_spec.width}x{video_spec.height}:fps={video_spec.fps}"
            ),
            "-t",
            f"{duration:.3f}",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-crf",
            "18",
            "-pix_fmt",
            "yuv420p",
            "-movflags",
            "+faststart",
            str(output),
        ]
    )
    return output


def generate_test_scene(
    output_path: Path,
    *,
    logo_path: Path,
    overlay_path: Path,
    image_path: Path | None = None,
    spec: VideoSpec | None = None,
) -> Path:
    """Generate a simple composed scene with text, image, overlay, logo, and transition."""
    video_spec = spec or DEFAULT_SPEC
    work_dir = output_path.parent
    base_a = generate_test_video(work_dir / ".scene_a.mp4", label="Scene A", color="0x0f766e", duration=3.0, spec=video_spec)
    base_b = generate_test_text_video(work_dir / ".scene_b.mp4", text="SCENE", duration=3.0, spec=video_spec)
    merged = fade_transition(base_a, base_b, duration=0.5, output_path=work_dir / ".scene_merged.mp4", spec=video_spec)
    with_text = overlay_text(
        merged,
        text="Scene Test",
        font="Arial",
        font_size=64,
        color="white",
        position="top_center",
        output_path=work_dir / ".scene_text.mp4",
        spec=video_spec,
    )
    image_source = image_path or logo_path
    with_image = overlay_image(
        with_text,
        image_source,
        position="center",
        scale=0.25,
        opacity=0.85,
        output_path=work_dir / ".scene_image.mp4",
        spec=video_spec,
    )
    with_overlay = overlay_logo(
        with_image,
        logo_path,
        position="top_right",
        scale=0.12,
        opacity=0.95,
        output_path=work_dir / ".scene_logo.mp4",
        spec=video_spec,
    )
    from core.composition.layers.render import render_layers

    layers = merge_layers(
        [
            create_layer("background", "background", source=with_overlay),
            create_layer("overlay", "overlay", source=overlay_path, position="bottom_center", scale=0.35, opacity=0.7),
        ]
    )
    return render_layers(layers, output_path=output_path, base_video=with_overlay, spec=video_spec)
