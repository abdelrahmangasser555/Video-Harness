"""Scene segment detection for assembled project videos."""

from __future__ import annotations

import json
import re
import subprocess
from pathlib import Path

from scenedetect import SceneManager, open_video
from scenedetect.detectors import ContentDetector

from core.media.ffmpeg_utils import require_ffmpeg
from core.media.video import get_video_info
from core.models.project import Project, VideoClassification
from core.models.transcript import SceneSegment, VideoStructure


def detect_scene_segments(
    project: Project,
    assembled_name: str = "assembled.mp4",
) -> list[SceneSegment]:
    """Detect logical sections in the assembled canonical video."""
    assembled_path = project.out_dir / assembled_name
    if not assembled_path.is_file():
        raise FileNotFoundError(f"assembled video not found: {assembled_path}")

    video_info = get_video_info(assembled_path)
    duration = video_info.duration
    structure = _load_video_structure(project)

    boundaries: set[float] = {0.0, duration}
    boundaries.update(_clip_boundaries(structure))
    boundaries.update(_scene_cut_boundaries(assembled_path))
    boundaries.update(_silence_boundaries(assembled_path))

    sorted_boundaries = sorted(boundaries)
    unique_boundaries: list[float] = []
    for value in sorted_boundaries:
        if not unique_boundaries or abs(value - unique_boundaries[-1]) > 0.25:
            unique_boundaries.append(min(max(value, 0.0), duration))

    if unique_boundaries[-1] < duration:
        unique_boundaries.append(duration)

    segments: list[SceneSegment] = []
    for index in range(len(unique_boundaries) - 1):
        start = unique_boundaries[index]
        end = unique_boundaries[index + 1]
        if end - start < 0.5:
            continue

        segment_type = _resolve_segment_type(structure, start, end)
        segments.append(
            SceneSegment(
                id=f"segment_{index + 1:03d}",
                start=round(start, 3),
                end=round(end, 3),
                type=segment_type,
            )
        )

    output_path = project.out_dir / "scene_segments.json"
    payload = [segment.model_dump(mode="json") for segment in segments]
    output_path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return segments


def _load_video_structure(project: Project) -> VideoStructure | None:
    structure_path = project.out_dir / "video_structure.json"
    if not structure_path.is_file():
        return None
    data = json.loads(structure_path.read_text(encoding="utf-8"))
    return VideoStructure.model_validate(data)


def _clip_boundaries(structure: VideoStructure | None) -> set[float]:
    if structure is None:
        return set()
    return {clip.start for clip in structure.clips if clip.start > 0.0} | {
        clip.end for clip in structure.clips if clip.end > 0.0
    }


def _scene_cut_boundaries(video_path: Path) -> set[float]:
    video = open_video(str(video_path))
    scene_manager = SceneManager()
    scene_manager.add_detector(ContentDetector(threshold=27.0))
    scene_manager.detect_scenes(video)

    boundaries: set[float] = set()
    for scene_start, _scene_end in scene_manager.get_scene_list():
        boundaries.add(float(scene_start.seconds))
    return boundaries


def _silence_boundaries(video_path: Path) -> set[float]:
    ffmpeg = require_ffmpeg()
    completed = subprocess.run(
        [
            ffmpeg,
            "-hide_banner",
            "-i",
            str(video_path),
            "-af",
            "silencedetect=noise=-35dB:d=0.6",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=False,
    )

    output = completed.stderr
    boundaries: set[float] = set()
    for line in output.splitlines():
        start_match = re.search(r"silence_start:\s*([0-9.]+)", line)
        end_match = re.search(r"silence_end:\s*([0-9.]+)", line)
        if start_match:
            boundaries.add(float(start_match.group(1)))
        if end_match:
            boundaries.add(float(end_match.group(1)))
    return boundaries


def _resolve_segment_type(
    structure: VideoStructure | None,
    start: float,
    end: float,
) -> VideoClassification | str:
    midpoint = (start + end) / 2.0
    if structure is not None:
        for clip in structure.clips:
            if clip.start <= midpoint < clip.end:
                return clip.type

    if _is_silent_segment(start, end):
        return "silence"
    return "unknown"


def _is_silent_segment(start: float, end: float) -> bool:
    return (end - start) <= 0.8
