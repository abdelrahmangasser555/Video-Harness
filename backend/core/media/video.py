"""Video analysis and transformation utilities."""

from __future__ import annotations

import shutil
from pathlib import Path

import cv2
import numpy as np
from scenedetect import SceneManager, open_video
from scenedetect.detectors import ContentDetector

from core.media.ffmpeg_utils import parse_video_info, probe_media, run_ffmpeg
from core.media.project_loader import VIDEO_EXTENSIONS, get_raw_videos
from core.models.project import Project, VideoClassification, VideoInfo


def get_video_info(video_path: str | Path) -> VideoInfo:
    """Return duration, fps, codec, resolution, audio channels, bitrate, and format."""
    path = Path(video_path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"video not found: {path}")
    return parse_video_info(path)


def extract_audio(
    project: Project,
    source_path: str | Path | None = None,
    output_name: str = "extracted_audio.wav",
) -> Path:
    """Extract audio from a project video into ``out/extracted_audio.wav``."""
    video_path = _resolve_source_video(project, source_path)
    output_path = project.out_dir / output_name
    project.out_dir.mkdir(parents=True, exist_ok=True)

    run_ffmpeg(
        [
            "-y",
            "-i",
            str(video_path),
            "-vn",
            "-acodec",
            "pcm_s16le",
            "-ar",
            "44100",
            "-ac",
            "2",
            str(output_path),
        ]
    )
    return output_path


def extract_frames(
    project: Project,
    interval_seconds: float = 1.0,
    source_path: str | Path | None = None,
) -> Path:
    """Extract frames at a fixed interval into ``out/frames/``."""
    if interval_seconds <= 0:
        raise ValueError("interval_seconds must be greater than zero")

    video_path = _resolve_source_video(project, source_path)
    frames_dir = project.out_dir / "frames"
    frames_dir.mkdir(parents=True, exist_ok=True)

    for existing_frame in frames_dir.glob("frame_*.jpg"):
        existing_frame.unlink()

    output_pattern = str(frames_dir / "frame_%04d.jpg")
    run_ffmpeg(
        [
            "-y",
            "-i",
            str(video_path),
            "-vf",
            f"fps=1/{interval_seconds}",
            "-qscale:v",
            "2",
            output_pattern,
        ]
    )
    return frames_dir


def classify_video_type(video_path: str | Path) -> VideoClassification:
    """Classify a video using lightweight heuristics."""
    path = Path(video_path).resolve()
    info = get_video_info(path)

    if info.codec == "none" or (info.width == 0 and info.height == 0):
        return "audio_only"

    motion_score, edge_density, scene_changes = _analyze_video_signals(path, info)
    aspect_ratio = info.width / max(info.height, 1)

    if aspect_ratio < 0.85 and motion_score < 0.03:
        return "headshot"

    if aspect_ratio >= 1.2 and edge_density > 0.12 and motion_score < 0.05:
        return "screen_recording"

    if scene_changes <= 2 and motion_score < 0.04 and edge_density > 0.08:
        return "presentation"

    if motion_score > 0.08 or scene_changes >= 5:
        return "mixed"

    if motion_ratio_is_ambiguous(motion_score, edge_density):
        return "unknown"

    return "unknown"


def merge_videos(
    project: Project,
    output_name: str = "assembled.mp4",
    video_paths: list[Path] | None = None,
) -> Path:
    """Concatenate project videos into ``out/assembled.mp4``."""
    sources = video_paths or get_raw_videos(project)
    video_sources = [path for path in sources if path.suffix.lower() in VIDEO_EXTENSIONS]
    if not video_sources:
        raise ValueError("no video files available to merge")

    project.out_dir.mkdir(parents=True, exist_ok=True)
    output_path = project.out_dir / output_name

    if len(video_sources) == 1:
        shutil.copy2(video_sources[0], output_path)
        return output_path

    concat_file = project.out_dir / ".concat_list.txt"
    concat_lines = []
    for source in video_sources:
        escaped = str(source.resolve()).replace("'", "'\\''")
        concat_lines.append(f"file '{escaped}'")
    concat_file.write_text("\n".join(concat_lines) + "\n", encoding="utf-8")

    try:
        run_ffmpeg(
            [
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_file),
                "-c",
                "copy",
                str(output_path),
            ]
        )
    finally:
        if concat_file.exists():
            concat_file.unlink()

    return output_path


def _resolve_source_video(project: Project, source_path: str | Path | None) -> Path:
    if source_path is not None:
        candidate = Path(source_path)
        if not candidate.is_absolute():
            candidate = (project.root / candidate).resolve()
        if not candidate.is_file():
            raise FileNotFoundError(f"source video not found: {candidate}")
        return candidate

    videos = [path for path in get_raw_videos(project) if path.suffix.lower() in VIDEO_EXTENSIONS]
    if not videos:
        raise ValueError("no raw video files found for processing")
    return videos[0]


def _analyze_video_signals(path: Path, info: VideoInfo) -> tuple[float, float, int]:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        return 0.0, 0.0, 0

    frame_count = max(int(cap.get(cv2.CAP_PROP_FRAME_COUNT)), 1)
    sample_count = 8
    indices = np.linspace(0, frame_count - 1, num=sample_count, dtype=int)

    previous_gray: np.ndarray | None = None
    motion_scores: list[float] = []
    edge_densities: list[float] = []

    for index in indices:
        cap.set(cv2.CAP_PROP_POS_FRAMES, int(index))
        success, frame = cap.read()
        if not success:
            continue

        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 80, 160)
        edge_densities.append(float(np.count_nonzero(edges)) / float(edges.size))

        if previous_gray is not None:
            diff = cv2.absdiff(gray, previous_gray)
            motion_scores.append(float(np.mean(diff)) / 255.0)
        previous_gray = gray

    cap.release()
    motion_score = float(np.mean(motion_scores)) if motion_scores else 0.0
    edge_density = float(np.mean(edge_densities)) if edge_densities else 0.0
    scene_changes = _count_scene_changes(path, info.duration)
    return motion_score, edge_density, scene_changes


def _count_scene_changes(path: Path, duration: float) -> int:
    if duration <= 0:
        return 0

    video = open_video(str(path))
    scene_manager = SceneManager()
    scene_manager.add_detector(ContentDetector(threshold=27.0))
    scene_manager.detect_scenes(video)
    return len(scene_manager.get_scene_list())


def motion_ratio_is_ambiguous(motion_score: float, edge_density: float) -> bool:
    return 0.04 <= motion_score <= 0.08 and 0.08 <= edge_density <= 0.12
