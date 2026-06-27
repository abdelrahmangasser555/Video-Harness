"""Canonical base video composition for VideoOS projects."""

from __future__ import annotations

import json
import shutil
from pathlib import Path

from core.media.ffmpeg_utils import run_ffmpeg
from core.media.project_loader import AUDIO_EXTENSIONS, VIDEO_EXTENSIONS, get_raw_videos
from core.media.video import classify_video_type, get_video_info, merge_videos
from core.models.project import AssemblyConfig, Project, VideoClassification
from core.models.transcript import ClipStructure, VideoStructure


def compose_base_video(
    project: Project,
    layout: str | None = None,
    output_name: str = "assembled.mp4",
) -> Path:
    """Compose a single unified source video from raw project assets.

    Synchronizes and composes media without editing, transitions, overlays,
    branding, or motion graphics beyond layout-specific composition.
    """
    assembly = project.config.assembly or AssemblyConfig()
    selected_layout = layout or assembly.layout
    project.out_dir.mkdir(parents=True, exist_ok=True)
    output_path = project.out_dir / output_name

    raw_media = get_raw_videos(project)
    video_sources = [path for path in raw_media if path.suffix.lower() in VIDEO_EXTENSIONS]
    audio_sources = [path for path in raw_media if path.suffix.lower() in AUDIO_EXTENSIONS]

    if selected_layout == "audio_only":
        composed = _compose_audio_only(project, video_sources, audio_sources, output_path)
    elif selected_layout == "picture_in_picture":
        composed = _compose_picture_in_picture(project, assembly, video_sources, output_path)
    elif selected_layout == "headshot":
        composed = _compose_single_type(project, video_sources, "headshot", output_path)
    elif selected_layout == "screen_recording":
        composed = _compose_single_type(project, video_sources, "screen_recording", output_path)
    else:
        ordered_videos = _resolve_ordered_videos(project, assembly, video_sources)
        composed = merge_videos(project, output_name=output_name, video_paths=ordered_videos)

    structure = _build_video_structure(project, composed, selected_layout, video_sources)
    save_video_structure(project, structure)
    return composed


def save_video_structure(project: Project, structure: VideoStructure) -> Path:
    """Persist ``video_structure.json`` under the project ``out/`` directory."""
    output_path = project.out_dir / "video_structure.json"
    output_path.write_text(
        json.dumps(structure.model_dump(mode="json"), indent=2) + "\n",
        encoding="utf-8",
    )
    return output_path


def _compose_single_type(
    project: Project,
    video_sources: list[Path],
    preferred_type: VideoClassification,
    output_path: Path,
) -> Path:
    if not video_sources:
        raise ValueError(f"no video sources available for {preferred_type} layout")

    selected = _select_clip_by_type(video_sources, preferred_type) or video_sources[0]
    shutil.copy2(selected, output_path)
    return output_path


def _compose_picture_in_picture(
    project: Project,
    assembly: AssemblyConfig,
    video_sources: list[Path],
    output_path: Path,
) -> Path:
    if len(video_sources) < 2 and not (assembly.primary_clip and assembly.secondary_clip):
        raise ValueError("picture_in_picture layout requires at least two video sources")

    primary = _resolve_configured_clip(project, assembly.primary_clip)
    secondary = _resolve_configured_clip(project, assembly.secondary_clip)

    if primary is None or secondary is None:
        classified = {path: classify_video_type(path) for path in video_sources}
        screen_candidates = [path for path, label in classified.items() if label == "screen_recording"]
        headshot_candidates = [path for path, label in classified.items() if label == "headshot"]
        primary = primary or (screen_candidates[0] if screen_candidates else video_sources[0])
        secondary = secondary or (
            headshot_candidates[0]
            if headshot_candidates
            else video_sources[1] if len(video_sources) > 1 else video_sources[0]
        )

    run_ffmpeg(
        [
            "-y",
            "-i",
            str(primary),
            "-i",
            str(secondary),
            "-filter_complex",
            "[1:v]scale=iw/5:-1[pip];[0:v][pip]overlay=W-w-20:20",
            "-c:v",
            "libx264",
            "-preset",
            "fast",
            "-c:a",
            "aac",
            str(output_path),
        ]
    )
    return output_path


def _compose_audio_only(
    project: Project,
    video_sources: list[Path],
    audio_sources: list[Path],
    output_path: Path,
) -> Path:
    assembly = project.config.assembly or AssemblyConfig()
    width, height = _parse_resolution(project.config.resolution)

    if audio_sources:
        audio_path = audio_sources[0]
    elif video_sources:
        audio_path = project.out_dir / ".assembly_audio.wav"
        run_ffmpeg(
            [
                "-y",
                "-i",
                str(video_sources[0]),
                "-vn",
                "-acodec",
                "pcm_s16le",
                "-ar",
                "44100",
                "-ac",
                "2",
                str(audio_path),
            ]
        )
    else:
        raise ValueError("audio_only layout requires an audio or video source")

    audio_info = get_video_info(audio_path) if audio_path.suffix.lower() in VIDEO_EXTENSIONS else None
    duration = audio_info.duration if audio_info else _probe_audio_duration(audio_path)

    if assembly.background_image:
        image_path = _resolve_configured_clip(project, assembly.background_image)
        if image_path is None:
            raise FileNotFoundError(f"background image not found: {assembly.background_image}")
        run_ffmpeg(
            [
                "-y",
                "-loop",
                "1",
                "-i",
                str(image_path),
                "-i",
                str(audio_path),
                "-c:v",
                "libx264",
                "-tune",
                "stillimage",
                "-pix_fmt",
                "yuv420p",
                "-t",
                f"{duration:.3f}",
                "-c:a",
                "aac",
                "-shortest",
                str(output_path),
            ]
        )
    else:
        run_ffmpeg(
            [
                "-y",
                "-f",
                "lavfi",
                "-i",
                f"color=c=black:s={width}x{height}:r={project.config.fps}",
                "-i",
                str(audio_path),
                "-t",
                f"{duration:.3f}",
                "-c:v",
                "libx264",
                "-pix_fmt",
                "yuv420p",
                "-c:a",
                "aac",
                "-shortest",
                str(output_path),
            ]
        )

    temp_audio = project.out_dir / ".assembly_audio.wav"
    if temp_audio.exists():
        temp_audio.unlink()
    return output_path


def _resolve_ordered_videos(
    project: Project,
    assembly: AssemblyConfig,
    video_sources: list[Path],
) -> list[Path]:
    if not assembly.clip_paths:
        return video_sources

    ordered: list[Path] = []
    for configured_path in assembly.clip_paths:
        resolved = _resolve_configured_clip(project, configured_path)
        if resolved is None:
            raise FileNotFoundError(f"configured clip not found: {configured_path}")
        ordered.append(resolved)
    return ordered


def _resolve_configured_clip(project: Project, configured_path: str | None) -> Path | None:
    if configured_path is None:
        return None
    candidate = Path(configured_path)
    if not candidate.is_absolute():
        candidate = (project.root / candidate).resolve()
    return candidate if candidate.is_file() else None


def _select_clip_by_type(
    clips: list[Path],
    preferred_type: VideoClassification,
) -> Path | None:
    for clip in clips:
        if classify_video_type(clip) == preferred_type:
            return clip
    return None


def _build_video_structure(
    project: Project,
    assembled_path: Path,
    layout: str,
    source_videos: list[Path],
) -> VideoStructure:
    assembled_info = get_video_info(assembled_path)
    clip_entries: list[ClipStructure] = []
    timeline_offset = 0.0

    if layout == "picture_in_picture":
        clip_entries.append(
            ClipStructure(
                path=str(assembled_path.relative_to(project.root)),
                start=0.0,
                end=assembled_info.duration,
                type="mixed",
            )
        )
    elif len(source_videos) == 1:
        clip_type = classify_video_type(source_videos[0])
        clip_entries.append(
            ClipStructure(
                path=str(source_videos[0].relative_to(project.root)),
                start=0.0,
                end=assembled_info.duration,
                type=clip_type,
            )
        )
    else:
        for source in source_videos:
            source_info = get_video_info(source)
            clip_type = classify_video_type(source)
            clip_entries.append(
                ClipStructure(
                    path=str(source.relative_to(project.root)),
                    start=timeline_offset,
                    end=timeline_offset + source_info.duration,
                    type=clip_type,
                )
            )
            timeline_offset += source_info.duration

    return VideoStructure(
        layout=layout,
        duration=assembled_info.duration,
        resolution=assembled_info.resolution,
        clips=clip_entries,
    )


def _parse_resolution(resolution: str) -> tuple[int, int]:
    width_text, height_text = resolution.lower().split("x", maxsplit=1)
    return int(width_text), int(height_text)


def _probe_audio_duration(audio_path: Path) -> float:
    import librosa

    duration = float(librosa.get_duration(path=str(audio_path)))
    if duration <= 0:
        raise ValueError(f"could not determine audio duration for {audio_path}")
    return duration
