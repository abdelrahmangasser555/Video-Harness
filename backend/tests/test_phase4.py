"""Phase 4 composition test — configure everything at the top of this file."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from core.composition.ffmpeg_comp import has_audio_stream, has_video_stream
from core.composition.layouts.layouts import picture_in_picture, split_screen
from core.composition.layouts.youtube_layout import youtube_speaker_animation_layout
from core.composition.transitions.transitions import (
    blur_transition,
    fade_transition,
    slide_left_transition,
    slide_up_transition,
    wipe_transition,
    zoom_transition,
)
from core.media.ffmpeg_utils import parse_video_info, require_ffprobe
from core.models.composition import VideoSpec, YoutubeLayoutConfig
from tests.test_config import PROJECT_NAME

# =============================================================================
# OUTPUT
# =============================================================================
# Directory under projects/<project>/out/ where all Phase 4 artifacts are written.
OUTPUT_SUBDIR = "phase4"

# Delete previous Phase 4 outputs before each run.
CLEAR_OUTPUT_BEFORE_RUN = True

# =============================================================================
# CANVAS — YouTube landscape 16:9
# =============================================================================
OUTPUT_WIDTH = 1920
OUTPUT_HEIGHT = 1080
OUTPUT_FPS = 30

# =============================================================================
# SOURCE VIDEOS (projects/project_test_001/raw/)
# =============================================================================
# Speaker / camera clip (your talking-head video).
SPEAKER_RAW_FILE = "video test 1.mp4"
# Animation / b-roll clip shown in the center.
ANIMATION_RAW_FILE = "video test 2.mp4"

# Cap processing length (seconds). None = use full clip duration.
MAX_DURATION_SECONDS: float | None = 20.0

# =============================================================================
# YOUTUBE LAYOUT — smooth talk → animation → speaker moves to corner
# =============================================================================
# Corner positions: top_right | top_left | bottom_right | bottom_left
SPEAKER_CORNER = "top_right"
# Max fraction of canvas used for pip (aspect ratio of source is preserved).
SPEAKER_PIP_SCALE = 0.28
# How much of the canvas the center animation may occupy.
ANIMATION_CENTER_SCALE = 0.65
# Seconds you talk alone before animation appears.
SOLO_TALK_SECONDS = 3.0
# How long the center animation fades in.
ANIMATION_FADE_IN_SECONDS = 1.0
# How long the speaker takes to move from center to the corner.
SPEAKER_MOVE_SECONDS = 1.2
# Override auto timing (seconds). None = use SOLO_TALK_SECONDS / derived move time.
ANIMATION_ENTER_AT: float | None = None
SPEAKER_MOVE_AT: float | None = None
# Keep speaker audio when animation covers the frame.
PRESERVE_SPEAKER_AUDIO = True

# Transition used when speaker moves from fullscreen to corner pip.
# Options: fade | slide_left | slide_right | slide_up | slide_down | zoom | blur | wipe
YOUTUBE_MOVE_TRANSITION = "slide_left"

# =============================================================================
# STATIC LAYOUT DEMOS — pip in each corner + split screen
# =============================================================================
# Generate one file per corner with animation behind and speaker pip on top.
GENERATE_CORNER_PIP_DEMOS = True
# Corners to render when GENERATE_CORNER_PIP_DEMOS is True.
PIP_CORNERS = ("top_right", "top_left", "bottom_right", "bottom_left")
# Split screen: animation left, speaker right (both letterboxed, aspect preserved).
GENERATE_SPLIT_SCREEN = True

# =============================================================================
# TRANSITION DEMOS — clip-to-clip transitions on your raw videos
# =============================================================================
GENERATE_TRANSITION_DEMOS = True
# Each entry: (output filename, transition function name)
TRANSITION_DEMOS: tuple[tuple[str, str], ...] = (
    ("transition_fade.mp4", "fade"),
    ("transition_slide_left.mp4", "slide_left"),
    ("transition_slide_up.mp4", "slide_up"),
    ("transition_zoom.mp4", "zoom"),
    ("transition_blur.mp4", "blur"),
    ("transition_wipe.mp4", "wipe"),
)
TRANSITION_DURATION_SECONDS = 0.8

# =============================================================================
# FINAL COMPOSED OUTPUT
# =============================================================================
FINAL_OUTPUT_NAME = "phase4_final.mp4"
REPORT_NAME = "phase4_report.json"

_TRANSITION_MAP = {
    "fade": fade_transition,
    "slide_left": slide_left_transition,
    "slide_up": slide_up_transition,
    "zoom": zoom_transition,
    "blur": blur_transition,
    "wipe": wipe_transition,
}


def _video_spec() -> VideoSpec:
    return VideoSpec(width=OUTPUT_WIDTH, height=OUTPUT_HEIGHT, fps=OUTPUT_FPS)


def _project_paths(repo_root: Path) -> tuple[Path, Path, Path]:
    project = repo_root / "projects" / PROJECT_NAME
    raw = project / "raw"
    output = project / "out" / OUTPUT_SUBDIR
    return project, raw, output


def _require_raw_videos(raw_dir: Path) -> tuple[Path, Path]:
    speaker = raw_dir / SPEAKER_RAW_FILE
    animation = raw_dir / ANIMATION_RAW_FILE
    if not speaker.is_file() or not animation.is_file():
        pytest.skip(f"raw videos missing in {raw_dir}")
    return speaker, animation


def _clear_output(output_dir: Path) -> None:
    if output_dir.is_dir():
        shutil.rmtree(output_dir)
    output_dir.mkdir(parents=True, exist_ok=True)


def _assert_playable(path: Path) -> None:
    ffprobe = require_ffprobe()
    result = subprocess.run(
        [ffprobe, "-v", "error", "-show_entries", "format=duration", str(path)],
        capture_output=True,
        text=True,
        check=False,
    )
    assert result.returncode == 0, result.stderr


def _assert_video(path: Path, spec: VideoSpec) -> dict[str, float | int | str]:
    assert path.is_file(), f"missing: {path}"
    _assert_playable(path)
    assert has_video_stream(path)
    info = parse_video_info(path)
    assert info.width == spec.width, f"{path} width {info.width} != {spec.width}"
    assert info.height == spec.height, f"{path} height {info.height} != {spec.height}"
    assert info.duration > 0.5
    assert abs(info.fps - spec.fps) <= 2.0
    return {
        "duration": info.duration,
        "width": info.width,
        "height": info.height,
        "fps": info.fps,
        "resolution": info.resolution,
    }


def test_phase4_composition(ensured_test_project: Path, repo_root: Path) -> None:
    """Run the configurable Phase 4 pipeline on raw project videos."""
    _, raw_dir, output_dir = _project_paths(repo_root)
    speaker_video, animation_video = _require_raw_videos(raw_dir)
    spec = _video_spec()

    if CLEAR_OUTPUT_BEFORE_RUN:
        _clear_output(output_dir)
    else:
        output_dir.mkdir(parents=True, exist_ok=True)

    layout_config = YoutubeLayoutConfig(
        speaker_corner=SPEAKER_CORNER,  # type: ignore[arg-type]
        speaker_pip_scale=SPEAKER_PIP_SCALE,
        animation_center_scale=ANIMATION_CENTER_SCALE,
        solo_talk_seconds=SOLO_TALK_SECONDS,
        animation_fade_in_seconds=ANIMATION_FADE_IN_SECONDS,
        speaker_move_seconds=SPEAKER_MOVE_SECONDS,
        animation_enter_at=ANIMATION_ENTER_AT,
        speaker_move_at=SPEAKER_MOVE_AT,
        preserve_speaker_audio=PRESERVE_SPEAKER_AUDIO,
        max_duration=MAX_DURATION_SECONDS,
    )

    generated: list[str] = []
    durations: dict[str, float] = {}

    def _track(name: str, path: Path) -> None:
        meta = _assert_video(path, spec)
        generated.append(name)
        durations[name] = float(meta["duration"])
        if PRESERVE_SPEAKER_AUDIO and path.suffix == ".mp4":
            assert has_audio_stream(path), f"expected speaker audio in {name}"

    youtube_final = youtube_speaker_animation_layout(
        speaker_video,
        animation_video,
        output_dir / FINAL_OUTPUT_NAME,
        config=layout_config,
        spec=spec,
        transition=YOUTUBE_MOVE_TRANSITION,
    )
    _track(FINAL_OUTPUT_NAME, youtube_final)

    if GENERATE_CORNER_PIP_DEMOS:
        for corner in PIP_CORNERS:
            name = f"pip_{corner}.mp4"
            path = picture_in_picture(
                animation_video,
                speaker_video,
                position=corner,
                scale=SPEAKER_PIP_SCALE,
                output_path=output_dir / name,
                spec=spec,
                audio_from="secondary",
            )
            _track(name, path)

    if GENERATE_SPLIT_SCREEN:
        split_path = split_screen(
            animation_video,
            speaker_video,
            output_dir / "split_screen.mp4",
            spec=spec,
            audio_from="right",
        )
        _track("split_screen.mp4", split_path)

    if GENERATE_TRANSITION_DEMOS:
        for filename, transition_name in TRANSITION_DEMOS:
            transition_fn = _TRANSITION_MAP[transition_name]
            path = transition_fn(
                speaker_video,
                animation_video,
                TRANSITION_DURATION_SECONDS,
                output_dir / filename,
                spec=spec,
            )
            _track(filename, path)

    report = {
        "tests_passed": True,
        "resolution": f"{OUTPUT_WIDTH}x{OUTPUT_HEIGHT}",
        "fps": OUTPUT_FPS,
        "speaker_video": SPEAKER_RAW_FILE,
        "animation_video": ANIMATION_RAW_FILE,
        "layout": {
            "speaker_corner": SPEAKER_CORNER,
            "speaker_pip_scale": SPEAKER_PIP_SCALE,
            "animation_center_scale": ANIMATION_CENTER_SCALE,
            "solo_talk_seconds": SOLO_TALK_SECONDS,
            "animation_fade_in_seconds": ANIMATION_FADE_IN_SECONDS,
            "speaker_move_seconds": SPEAKER_MOVE_SECONDS,
            "preserve_speaker_audio": PRESERVE_SPEAKER_AUDIO,
        },
        "generated_files": generated,
        "durations": durations,
    }
    report_path = output_dir / REPORT_NAME
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    assert report_path.is_file()
