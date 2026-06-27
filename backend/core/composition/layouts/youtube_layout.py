"""YouTube-style speaker + animation layout utilities."""

from __future__ import annotations

from pathlib import Path

from core.composition.ffmpeg_comp import (
    DEFAULT_SPEC,
    compute_fit_dimensions,
    concat_videos,
    copy_stream_if_exists,
    encode_with_filter,
    ensure_parent,
    get_media_duration,
    get_video_dimensions,
    has_audio_stream,
    pip_corner_coordinates,
    run_xfade_transition,
    scale_video_filter,
    xfade_map,
)
from core.media.ffmpeg_utils import run_ffmpeg
from core.models.composition import VideoSpec, YoutubeLayoutConfig


def youtube_speaker_animation_layout(
    speaker_video: Path,
    animation_video: Path,
    output_path: Path,
    *,
    config: YoutubeLayoutConfig | None = None,
    spec: VideoSpec | None = None,
    transition: str = "slide_left",
) -> Path:
    """Compose a YouTube-style layout with smooth speaker-to-pip motion.

    Timeline:
      1. Speaker alone, centered and letterboxed (aspect ratio preserved).
      2. Animation fades into the center; speaker audio continues.
      3. Smooth transition moves the speaker from fullscreen to a corner pip.
      4. Animation stays in the center; speaker audio remains on the speaker track.
    """
    video_spec = spec or DEFAULT_SPEC
    layout = config or YoutubeLayoutConfig()
    output = ensure_parent(output_path)
    work_dir = output.parent

    speaker_w, speaker_h = get_video_dimensions(speaker_video)
    animation_w, animation_h = get_video_dimensions(animation_video)
    pip_w, pip_h = compute_fit_dimensions(
        speaker_w,
        speaker_h,
        video_spec.width,
        video_spec.height,
        layout.speaker_pip_scale,
    )
    anim_w, anim_h = compute_fit_dimensions(
        animation_w,
        animation_h,
        video_spec.width,
        video_spec.height,
        layout.animation_center_scale,
    )
    corner_x, corner_y = pip_corner_coordinates(
        layout.speaker_corner,
        pip_width=pip_w,
        pip_height=pip_h,
        margin=layout.margin,
    )

    duration = min(get_media_duration(speaker_video), get_media_duration(animation_video))
    if layout.max_duration is not None:
        duration = min(duration, layout.max_duration)

    t_anim = min(layout.animation_start(), duration)
    t_move = min(layout.speaker_move_start(), duration)
    fade_d = layout.animation_fade_in_seconds
    move_d = min(layout.speaker_move_seconds, max(duration - t_move, 0.1))
    reveal_d = max(t_move - t_anim, 0.0)
    hold_d = max(duration - t_move, 0.0)

    segments: list[Path] = []

    if t_anim > 0.05:
        segments.append(
            _render_speaker_solo(
                speaker_video,
                work_dir / ".yt_solo.mp4",
                spec=video_spec,
                duration=t_anim,
                background=layout.background_color,
            )
        )

    if reveal_d > 0.05:
        segments.append(
            _render_animation_reveal(
                speaker_video,
                animation_video,
                work_dir / ".yt_reveal.mp4",
                spec=video_spec,
                duration=reveal_d,
                anim_width=anim_w,
                anim_height=anim_h,
                fade_in_seconds=min(fade_d, reveal_d),
                background=layout.background_color,
            )
        )

    pip_hold = _render_pip_with_animation(
        speaker_video,
        animation_video,
        work_dir / ".yt_pip_hold.mp4",
        spec=video_spec,
        duration=max(hold_d, move_d + 0.1),
        pip_width=pip_w,
        pip_height=pip_h,
        anim_width=anim_w,
        anim_height=anim_h,
        corner_x=corner_x,
        corner_y=corner_y,
        background=layout.background_color,
        audio_from_speaker=layout.preserve_speaker_audio,
    )

    if move_d > 0.05 and reveal_d > 0.05:
        tail_lead = min(max(reveal_d * 0.5, 2.0), reveal_d)
        reveal_tail = _trim_video(
            work_dir / ".yt_reveal.mp4",
            work_dir / ".yt_reveal_tail.mp4",
            start=max(reveal_d - tail_lead, 0.0),
        )
        transition_clip = run_xfade_transition(
            reveal_tail,
            _trim_video(pip_hold, work_dir / ".yt_pip_head.mp4", end=move_d + 1.0),
            transition=xfade_map(transition),
            duration=move_d,
            output_path=work_dir / ".yt_move.mp4",
            spec=video_spec,
            easing="in_out_quint",
        )
        segments.append(transition_clip)
        if hold_d > move_d:
            segments.append(_trim_video(pip_hold, work_dir / ".yt_pip_tail.mp4", start=move_d))
    elif hold_d > 0.05:
        segments.append(pip_hold)

    if not segments:
        segments.append(pip_hold)

    if len(segments) == 1:
        return copy_stream_if_exists(segments[0], output)

    merged = concat_videos(segments, work_dir / ".yt_merged.mp4", spec=video_spec)
    if layout.preserve_speaker_audio and has_audio_stream(speaker_video):
        return _replace_audio(merged, speaker_video, output, duration=duration)
    return copy_stream_if_exists(merged, output)


def _render_speaker_solo(
    speaker_video: Path,
    output_path: Path,
    *,
    spec: VideoSpec,
    duration: float,
    background: str,
) -> Path:
    """Speaker fullscreen on a letterboxed canvas."""
    filter_complex = ";".join(
        [
            f"color=c={background}:s={spec.width}x{spec.height}:r={spec.fps}[canvas]",
            scale_video_filter("0:v", spec, "speaker"),
            "[canvas][speaker]overlay=0:0[vout]",
        ]
    )
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[speaker_video],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=spec,
        duration=duration,
    )


def _render_animation_reveal(
    speaker_video: Path,
    animation_video: Path,
    output_path: Path,
    *,
    spec: VideoSpec,
    duration: float,
    anim_width: int,
    anim_height: int,
    fade_in_seconds: float,
    background: str,
) -> Path:
    """Fade animation into the center while the speaker stays fullscreen."""
    filter_complex = ";".join(
        [
            f"color=c={background}:s={spec.width}x{spec.height}:r={spec.fps}[canvas]",
            (
                f"[1:v]scale={anim_width}:{anim_height}:force_original_aspect_ratio=decrease,"
                f"pad={anim_width}:{anim_height}:(ow-iw)/2:(oh-ih)/2,setsar=1,"
                f"fade=t=in:st=0:d={fade_in_seconds}:alpha=1[anim]"
            ),
            scale_video_filter("0:v", spec, "speaker"),
            "[canvas][anim]overlay=(main_w-overlay_w)/2:(main_h-overlay_h)/2[with_anim]",
            "[with_anim][speaker]overlay=0:0[vout]",
        ]
    )
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[speaker_video, animation_video],
        filter_complex=filter_complex,
        map_targets=["[vout]", "0:a?"],
        spec=spec,
        duration=duration,
    )


def _render_pip_with_animation(
    speaker_video: Path,
    animation_video: Path,
    output_path: Path,
    *,
    spec: VideoSpec,
    duration: float,
    pip_width: int,
    pip_height: int,
    anim_width: int,
    anim_height: int,
    corner_x: str,
    corner_y: str,
    background: str,
    audio_from_speaker: bool,
) -> Path:
    """Animation in the center with a corner speaker pip (aspect preserved)."""
    filter_complex = ";".join(
        [
            f"color=c={background}:s={spec.width}x{spec.height}:r={spec.fps}[canvas]",
            (
                f"[1:v]scale={anim_width}:{anim_height}:force_original_aspect_ratio=decrease,"
                f"pad={anim_width}:{anim_height}:(ow-iw)/2:(oh-ih)/2,setsar=1[anim]"
            ),
            (
                f"[0:v]scale={pip_width}:{pip_height}:force_original_aspect_ratio=decrease,"
                f"setsar=1[pip]"
            ),
            "[canvas][anim]overlay=(main_w-overlay_w)/2:(main_h-overlay_h)/2[with_anim]",
            f"[with_anim][pip]overlay={corner_x}:{corner_y}[vout]",
        ]
    )
    maps = ["[vout]"]
    if audio_from_speaker and has_audio_stream(speaker_video):
        maps.append("0:a")
    return encode_with_filter(
        ensure_parent(output_path),
        inputs=[speaker_video, animation_video],
        filter_complex=filter_complex,
        map_targets=maps,
        spec=spec,
        duration=duration,
    )


def _trim_video(source: Path, output_path: Path, *, start: float = 0.0, end: float | None = None) -> Path:
    """Trim a video clip."""
    output = ensure_parent(output_path)
    args = ["-y", "-ss", f"{start:.3f}", "-i", str(source.resolve())]
    if end is not None:
        args.extend(["-t", f"{max(end - start, 0.1):.3f}"])
    args.extend(["-c", "copy", str(output)])
    run_ffmpeg(args)
    return output


def _replace_audio(video: Path, audio_source: Path, output_path: Path, *, duration: float) -> Path:
    """Keep video from ``video`` and audio from ``audio_source``."""
    output = ensure_parent(output_path)
    run_ffmpeg(
        [
            "-y",
            "-i",
            str(video.resolve()),
            "-i",
            str(audio_source.resolve()),
            "-map",
            "0:v",
            "-map",
            "1:a?",
            "-t",
            f"{duration:.3f}",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-shortest",
            str(output),
        ]
    )
    return output
