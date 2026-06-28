"""Phase 4 composition test — configure everything at the top of this file."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from core.composition.animation.animation import ken_burns_reveal, punch_in_cut, zoom_in
from core.composition.hooks.hooks import apply_hook, apply_hooks
from core.composition.ffmpeg_comp import has_audio_stream, has_video_stream
from core.composition.layouts.layouts import picture_in_picture, split_screen
from core.composition.layouts.youtube_layout import youtube_speaker_animation_layout
from core.composition.testing.generators import generate_wide_reveal_animation
from core.composition.transitions.transitions import (
    blur_transition,
    dramatic_zoom_transition,
    dissolve_transition,
    smooth_fade_transition,
    whip_pan_transition,
    zoom_transition,
)
from core.composition.ffmpeg_comp import get_media_duration
from core.media.ffmpeg_utils import parse_video_info, require_ffprobe
from core.models.composition import VideoHook, VideoSpec, YoutubeLayoutConfig
from tests.test_config import PROJECT_NAME

# =============================================================================
# OUTPUT
# =============================================================================
OUTPUT_SUBDIR = "phase4"
CLEAR_OUTPUT_BEFORE_RUN = True

# =============================================================================
# CANVAS — YouTube landscape 16:9
# =============================================================================
OUTPUT_WIDTH = 1920
OUTPUT_HEIGHT = 1080
OUTPUT_FPS = 30

# =============================================================================
# SOURCE — only your speaker clip is used from raw/
# =============================================================================
# Your talking-head camera clip (the only raw file used).
SPEAKER_RAW_FILE = "video test 1.mp4"

# Synthetic wide motion-graphic reveal (generated each run, not raw video 2).
REVEAL_HEADLINE = "KEY INSIGHT"
REVEAL_METRIC = "+148% Growth"

# Cap speaker processing length (seconds). None = full clip.
MAX_DURATION_SECONDS: float | None = 20.0

# =============================================================================
# YOUTUBE LAYOUT — talk → reveal animation → speaker moves to corner
# =============================================================================
SPEAKER_CORNER = "top_right"
# Larger = more visible pip (aspect ratio preserved). Try 0.38–0.48.
SPEAKER_PIP_SCALE = 0.44
# How much canvas the center reveal animation fills.
ANIMATION_CENTER_SCALE = 0.88
# You talk alone before the reveal appears.
SOLO_TALK_SECONDS = 4.0
# How long the reveal fades in.
ANIMATION_FADE_IN_SECONDS = 1.8
# How long the reveal stays up while you are still fullscreen (was ~0.5s, now longer).
REVEAL_HOLD_SECONDS = 5.0
# How long the move from fullscreen to corner pip takes.
SPEAKER_MOVE_SECONDS = 2.0
ANIMATION_ENTER_AT: float | None = None
SPEAKER_MOVE_AT: float | None = None
PRESERVE_SPEAKER_AUDIO = True
# Transition when moving to pip: zoom | smooth | dramatic | whip | dissolve | blur
YOUTUBE_MOVE_TRANSITION = "dramatic"

# =============================================================================
# STATIC LAYOUT DEMOS — pip corners + split screen
# =============================================================================
GENERATE_CORNER_PIP_DEMOS = True
PIP_CORNERS = ("top_right", "top_left", "bottom_right", "bottom_left")
GENERATE_SPLIT_SCREEN = True

# =============================================================================
# TRANSITION DEMOS — modern eased transitions (speaker → reveal graphic)
# =============================================================================
GENERATE_TRANSITION_DEMOS = True
TRANSITION_DEMOS: tuple[tuple[str, str], ...] = (
    ("transition_smooth_fade.mp4", "smooth_fade"),
    ("transition_dramatic_zoom.mp4", "dramatic_zoom"),
    ("transition_whip_pan.mp4", "whip_pan"),
    ("transition_dissolve.mp4", "dissolve"),
    ("transition_blur.mp4", "blur"),
    ("transition_zoom.mp4", "zoom"),
)
# Longer = smoother, more cinematic (1.2–2.0 recommended).
TRANSITION_DURATION_SECONDS = 1.6

# =============================================================================
# ANIMATION DEMOS — full-clip motion (zoompan uses d=1 so video keeps playing)
# =============================================================================
GENERATE_ANIMATION_DEMOS = True
PUNCH_IN_AT_SECONDS = 2.5
PUNCH_IN_DURATION = 0.45
PUNCH_IN_ZOOM = 1.45
ZOOM_IN_STRENGTH = 0.35
KEN_BURNS_ZOOM_END = 1.30

# =============================================================================
# HOOK DEMOS — timed pattern interrupts at specific seconds
# Types: punch_in, crash_zoom, punch_out, slow_push, double_punch,
#        shake, whip_shake, flash, zoom_pulse
# =============================================================================
GENERATE_HOOK_DEMOS = True
GENERATE_INDIVIDUAL_HOOK_DEMOS = True

# Stacked on one clip so you can scrub and compare intensities side-by-side.
HOOK_SHOWCASE: tuple[dict[str, float | str], ...] = (
    {"hook_type": "punch_in", "at_seconds": 0.5, "duration": 0.4, "intensity": 1.35},
    {"hook_type": "crash_zoom", "at_seconds": 3.0, "duration": 0.35, "intensity": 1.55},
    {"hook_type": "double_punch", "at_seconds": 5.5, "duration": 0.55, "intensity": 1.4},
    {"hook_type": "slow_push", "at_seconds": 7.5, "duration": 1.2, "intensity": 1.28},
    {"hook_type": "zoom_pulse", "at_seconds": 10.0, "duration": 0.8, "intensity": 1.32},
    {"hook_type": "shake", "at_seconds": 12.0, "duration": 0.45, "shake_strength": 32.0},
    {"hook_type": "whip_shake", "at_seconds": 14.0, "duration": 0.4, "shake_strength": 40.0},
    {"hook_type": "flash", "at_seconds": 16.0, "duration": 0.18, "intensity": 1.65},
    {"hook_type": "punch_out", "at_seconds": 18.0, "duration": 0.5, "intensity": 1.42},
)

INDIVIDUAL_HOOK_DEMOS: tuple[tuple[str, dict[str, float | str]], ...] = (
    ("hook_punch_in_strong.mp4", {"hook_type": "punch_in", "at_seconds": 2.0, "duration": 0.45, "intensity": 1.5}),
    ("hook_crash_zoom.mp4", {"hook_type": "crash_zoom", "at_seconds": 2.0, "duration": 0.35, "intensity": 1.65}),
    ("hook_slow_push.mp4", {"hook_type": "slow_push", "at_seconds": 1.0, "duration": 2.0, "intensity": 1.35}),
    ("hook_shake.mp4", {"hook_type": "shake", "at_seconds": 2.0, "duration": 0.5, "shake_strength": 36.0}),
    ("hook_flash.mp4", {"hook_type": "flash", "at_seconds": 2.0, "duration": 0.2, "intensity": 1.7}),
)

# =============================================================================
# FINAL OUTPUT
# =============================================================================
FINAL_OUTPUT_NAME = "phase4_final.mp4"
REPORT_NAME = "phase4_report.json"

_TRANSITION_MAP = {
    "smooth_fade": smooth_fade_transition,
    "dramatic_zoom": dramatic_zoom_transition,
    "whip_pan": whip_pan_transition,
    "dissolve": dissolve_transition,
    "blur": blur_transition,
    "zoom": zoom_transition,
}


def _video_spec() -> VideoSpec:
    return VideoSpec(width=OUTPUT_WIDTH, height=OUTPUT_HEIGHT, fps=OUTPUT_FPS)


def _project_paths(repo_root: Path) -> tuple[Path, Path, Path]:
    project = repo_root / "projects" / PROJECT_NAME
    return project, project / "raw", project / "out" / OUTPUT_SUBDIR


def _require_speaker(raw_dir: Path) -> Path:
    speaker = raw_dir / SPEAKER_RAW_FILE
    if not speaker.is_file():
        pytest.skip(f"speaker video missing: {speaker}")
    return speaker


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


def _assert_video(path: Path, spec: VideoSpec, *, min_duration: float = 0.5) -> dict[str, float | int | str]:
    assert path.is_file(), f"missing: {path}"
    _assert_playable(path)
    assert has_video_stream(path)
    info = parse_video_info(path)
    assert info.width == spec.width
    assert info.height == spec.height
    assert info.duration >= min_duration
    assert abs(info.fps - spec.fps) <= 2.0
    return {
        "duration": info.duration,
        "width": info.width,
        "height": info.height,
        "fps": info.fps,
        "resolution": info.resolution,
    }


def test_phase4_composition(ensured_test_project: Path, repo_root: Path) -> None:
    """Run the configurable Phase 4 pipeline."""
    _, raw_dir, output_dir = _project_paths(repo_root)
    speaker_video = _require_speaker(raw_dir)
    spec = _video_spec()

    if CLEAR_OUTPUT_BEFORE_RUN:
        _clear_output(output_dir)
    else:
        output_dir.mkdir(parents=True, exist_ok=True)

    speaker_duration = get_media_duration(speaker_video)
    work_duration = (
        min(speaker_duration, MAX_DURATION_SECONDS)
        if MAX_DURATION_SECONDS is not None
        else speaker_duration
    )

    reveal_animation = generate_wide_reveal_animation(
        output_dir / "wide_reveal_animation.mp4",
        duration=work_duration,
        spec=spec,
        headline=REVEAL_HEADLINE,
        metric=REVEAL_METRIC,
    )

    layout_config = YoutubeLayoutConfig(
        speaker_corner=SPEAKER_CORNER,  # type: ignore[arg-type]
        speaker_pip_scale=SPEAKER_PIP_SCALE,
        animation_center_scale=ANIMATION_CENTER_SCALE,
        solo_talk_seconds=SOLO_TALK_SECONDS,
        animation_fade_in_seconds=ANIMATION_FADE_IN_SECONDS,
        reveal_hold_seconds=REVEAL_HOLD_SECONDS,
        speaker_move_seconds=SPEAKER_MOVE_SECONDS,
        animation_enter_at=ANIMATION_ENTER_AT,
        speaker_move_at=SPEAKER_MOVE_AT,
        preserve_speaker_audio=PRESERVE_SPEAKER_AUDIO,
        max_duration=MAX_DURATION_SECONDS,
    )

    generated: list[str] = []
    durations: dict[str, float] = {}

    def _track(name: str, path: Path, *, min_duration: float = 0.5) -> None:
        meta = _assert_video(path, spec, min_duration=min_duration)
        generated.append(name)
        durations[name] = float(meta["duration"])
        if (
            PRESERVE_SPEAKER_AUDIO
            and path.suffix == ".mp4"
            and "transition_" not in name
            and name != "wide_reveal_animation.mp4"
        ):
            assert has_audio_stream(path), f"expected speaker audio in {name}"

    _track("wide_reveal_animation.mp4", reveal_animation, min_duration=3.0)

    youtube_final = youtube_speaker_animation_layout(
        speaker_video,
        reveal_animation,
        output_dir / FINAL_OUTPUT_NAME,
        config=layout_config,
        spec=spec,
        transition=YOUTUBE_MOVE_TRANSITION,
    )
    _track(FINAL_OUTPUT_NAME, youtube_final, min_duration=8.0)

    solo_segment = output_dir / ".yt_solo.mp4"
    reveal_segment = output_dir / ".yt_reveal.mp4"
    if solo_segment.is_file():
        shutil.copy2(solo_segment, output_dir / "solo_segment.mp4")
        _track("solo_segment.mp4", output_dir / "solo_segment.mp4", min_duration=2.0)
    if reveal_segment.is_file():
        shutil.copy2(reveal_segment, output_dir / "reveal_segment.mp4")
        _track("reveal_segment.mp4", output_dir / "reveal_segment.mp4", min_duration=3.0)

    if GENERATE_CORNER_PIP_DEMOS:
        for corner in PIP_CORNERS:
            name = f"pip_{corner}.mp4"
            path = picture_in_picture(
                reveal_animation,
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
            reveal_animation,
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
                reveal_animation,
                TRANSITION_DURATION_SECONDS,
                output_dir / filename,
                spec=spec,
            )
            _track(filename, path, min_duration=TRANSITION_DURATION_SECONDS)

    if GENERATE_ANIMATION_DEMOS:
        punch_path = punch_in_cut(
            speaker_video,
            output_dir / "animation_punch_in.mp4",
            punch_at=PUNCH_IN_AT_SECONDS,
            punch_duration=PUNCH_IN_DURATION,
            peak_zoom=PUNCH_IN_ZOOM,
            spec=spec,
        )
        _track("animation_punch_in.mp4", punch_path)

        zoom_path = zoom_in(
            speaker_video,
            duration=min(work_duration, 8.0),
            strength=ZOOM_IN_STRENGTH,
            output_path=output_dir / "animation_zoom_in.mp4",
            spec=spec,
        )
        _track("animation_zoom_in.mp4", zoom_path)

        ken_path = ken_burns_reveal(
            speaker_video,
            output_dir / "animation_ken_burns.mp4",
            duration=min(work_duration, 10.0),
            zoom_end=KEN_BURNS_ZOOM_END,
            spec=spec,
        )
        _track("animation_ken_burns.mp4", ken_path)

    hook_entries: list[dict[str, float | str]] = []
    if GENERATE_HOOK_DEMOS:
        showcase_hooks = [VideoHook(**entry) for entry in HOOK_SHOWCASE]  # type: ignore[arg-type]
        hooks_path = apply_hooks(
            speaker_video,
            showcase_hooks,
            output_dir / "hooks_showcase.mp4",
            spec=spec,
        )
        _track("hooks_showcase.mp4", hooks_path, min_duration=12.0)
        hook_entries = [entry.copy() for entry in HOOK_SHOWCASE]

        if GENERATE_INDIVIDUAL_HOOK_DEMOS:
            for filename, entry in INDIVIDUAL_HOOK_DEMOS:
                hook = VideoHook(**entry)  # type: ignore[arg-type]
                path = apply_hook(
                    speaker_video,
                    hook,
                    output_dir / filename,
                    spec=spec,
                )
                _track(filename, path)

    report = {
        "tests_passed": True,
        "resolution": f"{OUTPUT_WIDTH}x{OUTPUT_HEIGHT}",
        "fps": OUTPUT_FPS,
        "speaker_video": SPEAKER_RAW_FILE,
        "animation_source": "synthetic_wide_reveal",
        "layout": {
            "speaker_corner": SPEAKER_CORNER,
            "speaker_pip_scale": SPEAKER_PIP_SCALE,
            "animation_center_scale": ANIMATION_CENTER_SCALE,
            "solo_talk_seconds": SOLO_TALK_SECONDS,
            "animation_fade_in_seconds": ANIMATION_FADE_IN_SECONDS,
            "reveal_hold_seconds": REVEAL_HOLD_SECONDS,
            "speaker_move_seconds": SPEAKER_MOVE_SECONDS,
            "youtube_move_transition": YOUTUBE_MOVE_TRANSITION,
            "preserve_speaker_audio": PRESERVE_SPEAKER_AUDIO,
        },
        "generated_files": generated,
        "durations": durations,
        "hooks_showcase": hook_entries,
    }
    report_path = output_dir / REPORT_NAME
    report_path.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    assert report_path.is_file()
