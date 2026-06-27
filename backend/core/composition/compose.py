"""High-level composition orchestration utilities."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from core.composition.audio.audio import add_background_music
from core.composition.ffmpeg_comp import (
    DEFAULT_SPEC,
    concat_videos,
    copy_stream_if_exists,
    ensure_parent,
    get_media_duration,
    run_xfade_transition,
    xfade_map,
)
from core.composition.layers.render import render_layers
from core.composition.overlays.overlays import overlay_branding
from core.media.ffmpeg_utils import run_ffmpeg
from core.models.composition import Layer, SceneSegment, VideoSpec


def compose_scene(
    layers: list[Layer],
    output_path: Path,
    *,
    base_video: Path | None = None,
    spec: VideoSpec | None = None,
) -> Path:
    """Render a scene from an ordered layer stack."""
    return render_layers(
        layers,
        output_path=output_path,
        base_video=base_video,
        spec=spec,
    )


def compose_project(
    scenes: list[SceneSegment],
    transitions: dict[str, float] | None,
    audio: Path | None,
    branding: dict[str, Any] | None,
    output_path: Path,
    *,
    spec: VideoSpec | None = None,
) -> Path:
    """Compose a full project video from scenes, transitions, audio, and branding."""
    video_spec = spec or DEFAULT_SPEC
    if not scenes:
        raise ValueError("scenes must not be empty")

    transition_duration = 0.5
    if transitions:
        transition_duration = float(next(iter(transitions.values()), transition_duration))

    current = scenes[0].video_path.resolve()
    work_dir = output_path.parent
    for index in range(1, len(scenes)):
        segment = scenes[index]
        transition_name = segment.transition or "fade"
        merged_path = work_dir / f".compose_transition_{index}.mp4"
        current = run_xfade_transition(
            current,
            segment.video_path,
            transition=xfade_map(transition_name),
            duration=segment.transition_duration or transition_duration,
            output_path=merged_path,
            spec=video_spec,
        )

    branded = current
    if branding:
        logo_path = branding.get("logo")
        if logo_path is not None:
            branded_path = work_dir / ".compose_branded.mp4"
            branded = overlay_branding(
                branded,
                Path(logo_path),
                primary_color=str(branding.get("primary_color", "#2563eb")),
                output_path=branded_path,
                spec=video_spec,
            )

    if audio is not None:
        music_path = work_dir / ".compose_music.mp4"
        volume = float(branding.get("music_volume", 0.25)) if branding else 0.25
        branded = add_background_music(
            branded,
            Path(audio),
            volume=volume,
            output_path=music_path,
        )

    return copy_stream_if_exists(branded, ensure_parent(output_path))


def merge_scenes(
    scene_videos: list[Path],
    output_path: Path,
    *,
    spec: VideoSpec | None = None,
) -> Path:
    """Concatenate scene videos into one clip."""
    return concat_videos(scene_videos, output_path, spec=spec)


def insert_scene(
    base_video: Path,
    scene_video: Path,
    insert_at: float,
    output_path: Path,
    *,
    spec: VideoSpec | None = None,
) -> Path:
    """Insert a scene clip at a timestamp by splicing before and after segments."""
    video_spec = spec or DEFAULT_SPEC
    output = ensure_parent(output_path)
    duration = get_media_duration(base_video)
    scene_duration = get_media_duration(scene_video)
    before_path = output.parent / ".insert_before.mp4"
    after_path = output.parent / ".insert_after.mp4"
    run_ffmpeg(
        [
            "-y",
            "-i",
            str(base_video.resolve()),
            "-t",
            f"{insert_at:.3f}",
            "-c",
            "copy",
            str(before_path),
        ]
    )
    run_ffmpeg(
        [
            "-y",
            "-ss",
            f"{insert_at:.3f}",
            "-i",
            str(base_video.resolve()),
            "-c",
            "copy",
            str(after_path),
        ]
    )
    return concat_videos([before_path, scene_video, after_path], output, spec=video_spec)


def replace_scene(
    base_video: Path,
    scene_video: Path,
    start: float,
    end: float,
    output_path: Path,
    *,
    spec: VideoSpec | None = None,
) -> Path:
    """Replace a segment of the base video with another scene clip."""
    video_spec = spec or DEFAULT_SPEC
    output = ensure_parent(output_path)
    before_path = output.parent / ".replace_before.mp4"
    after_path = output.parent / ".replace_after.mp4"
    run_ffmpeg(
        [
            "-y",
            "-i",
            str(base_video.resolve()),
            "-t",
            f"{start:.3f}",
            "-c",
            "copy",
            str(before_path),
        ]
    )
    run_ffmpeg(
        [
            "-y",
            "-ss",
            f"{end:.3f}",
            "-i",
            str(base_video.resolve()),
            "-c",
            "copy",
            str(after_path),
        ]
    )
    return concat_videos([before_path, scene_video, after_path], output, spec=video_spec)


def create_cutaway(
    base_video: Path,
    cutaway_video: Path,
    start: float,
    duration: float,
    output_path: Path,
    *,
    spec: VideoSpec | None = None,
) -> Path:
    """Insert a cutaway clip over a section of the base video."""
    return insert_scene(
        base_video,
        cutaway_video,
        insert_at=start,
        output_path=output_path,
        spec=spec,
    )


def return_from_cutaway(
    base_video: Path,
    cutaway_video: Path,
    cutaway_start: float,
    cutaway_duration: float,
    output_path: Path,
    *,
    spec: VideoSpec | None = None,
) -> Path:
    """Return to the base video after a cutaway segment."""
    return replace_scene(
        base_video,
        cutaway_video,
        start=cutaway_start,
        end=cutaway_start + cutaway_duration,
        output_path=output_path,
        spec=spec,
    )


def freeze_frame(
    video_path: Path,
    timestamp: float,
    duration: float,
    output_path: Path,
    *,
    spec: VideoSpec | None = None,
) -> Path:
    """Freeze a frame at ``timestamp`` for ``duration`` seconds."""
    video_spec = spec or DEFAULT_SPEC
    output = ensure_parent(output_path)
    before_path = output.parent / ".freeze_before.mp4"
    freeze_path = output.parent / ".freeze_frame.mp4"
    after_path = output.parent / ".freeze_after.mp4"
    run_ffmpeg(
        [
            "-y",
            "-i",
            str(video_path.resolve()),
            "-t",
            f"{timestamp:.3f}",
            "-c",
            "copy",
            str(before_path),
        ]
    )
    run_ffmpeg(
        [
            "-y",
            "-ss",
            f"{timestamp:.3f}",
            "-i",
            str(video_path.resolve()),
            "-frames:v",
            "1",
            "-f",
            "lavfi",
            "-i",
            f"color=c=black:s={video_spec.width}x{video_spec.height}:r={video_spec.fps}",
            "-filter_complex",
            f"[0:v]scale={video_spec.width}:{video_spec.height},loop=loop=-1:size=1,setpts=N/({video_spec.fps}*TB)[frozen]",
            "-map",
            "[frozen]",
            "-t",
            f"{duration:.3f}",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            str(freeze_path),
        ]
    )
    run_ffmpeg(
        [
            "-y",
            "-ss",
            f"{timestamp:.3f}",
            "-i",
            str(video_path.resolve()),
            "-c",
            "copy",
            str(after_path),
        ]
    )
    return concat_videos([before_path, freeze_path, after_path], output, spec=video_spec)


def switch_camera(
    video_a: Path,
    video_b: Path,
    timestamp: float,
    output_path: Path,
    *,
    spec: VideoSpec | None = None,
) -> Path:
    """Switch from camera A to camera B at a timestamp."""
    video_spec = spec or DEFAULT_SPEC
    output = ensure_parent(output_path)
    before_path = output.parent / ".switch_before.mp4"
    run_ffmpeg(
        [
            "-y",
            "-i",
            str(video_a.resolve()),
            "-t",
            f"{timestamp:.3f}",
            "-c",
            "copy",
            str(before_path),
        ]
    )
    run_ffmpeg(
        [
            "-y",
            "-ss",
            f"{timestamp:.3f}",
            "-i",
            str(video_b.resolve()),
            "-c",
            "copy",
            str(output.parent / ".switch_after.mp4"),
        ]
    )
    after_path = output.parent / ".switch_after.mp4"
    return concat_videos([before_path, after_path], output, spec=video_spec)
