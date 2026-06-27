"""Audio composition utilities."""

from __future__ import annotations

from pathlib import Path

from core.composition.ffmpeg_comp import (
    DEFAULT_SPEC,
    encode_with_filter,
    ensure_parent,
    get_media_duration,
    has_audio_stream,
)
from core.media.ffmpeg_utils import run_ffmpeg
from core.models.composition import VideoSpec


def add_sound_effect(
    video: Path,
    sound: Path,
    timestamp: float,
    volume: float,
    output_path: Path,
) -> Path:
    """Mix a sound effect into a video at a specific timestamp."""
    output = ensure_parent(output_path)
    delay_ms = max(int(timestamp * 1000), 0)
    vol = max(volume, 0.0)
    if has_audio_stream(video):
        filter_complex = (
            f"[1:a]adelay={delay_ms}|{delay_ms},volume={vol}[sfx];"
            f"[0:a][sfx]amix=inputs=2:duration=first:dropout_transition=0[aout]"
        )
        maps = ["0:v", "[aout]"]
    else:
        filter_complex = f"[1:a]adelay={delay_ms}|{delay_ms},volume={vol}[aout]"
        maps = ["0:v", "[aout]"]
    run_ffmpeg(
        [
            "-y",
            "-i",
            str(video.resolve()),
            "-i",
            str(sound.resolve()),
            "-filter_complex",
            filter_complex,
            "-map",
            maps[0],
            "-map",
            maps[1],
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            "192k",
            "-movflags",
            "+faststart",
            str(output),
        ]
    )
    return output


def add_background_music(
    video: Path,
    music: Path,
    volume: float,
    output_path: Path,
) -> Path:
    """Add background music under the video audio track."""
    output = ensure_parent(output_path)
    vol = max(volume, 0.0)
    if has_audio_stream(video):
        filter_complex = (
            f"[1:a]volume={vol}[music];"
            f"[0:a][music]amix=inputs=2:duration=first:dropout_transition=2[aout]"
        )
        maps = ["0:v", "[aout]"]
    else:
        filter_complex = f"[1:a]volume={vol}[aout]"
        maps = ["0:v", "[aout]"]
    run_ffmpeg(
        [
            "-y",
            "-i",
            str(video.resolve()),
            "-i",
            str(music.resolve()),
            "-filter_complex",
            filter_complex,
            "-map",
            maps[0],
            "-map",
            maps[1],
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-shortest",
            str(output),
        ]
    )
    return output


def duck_music(
    video: Path,
    target_volume: float,
    output_path: Path,
) -> Path:
    """Reduce background music volume while speech is present."""
    output = ensure_parent(output_path)
    volume = min(max(target_volume, 0.0), 1.0)
    filter_complex = f"[0:a]volume={volume}[aout]"
    run_ffmpeg(
        [
            "-y",
            "-i",
            str(video.resolve()),
            "-filter_complex",
            filter_complex,
            "-map",
            "0:v",
            "-map",
            "[aout]",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            str(output),
        ]
    )
    return output


def fade_audio(
    video: Path,
    fade_in: float,
    fade_out: float,
    output_path: Path,
) -> Path:
    """Apply audio fade-in and fade-out."""
    output = ensure_parent(output_path)
    duration = get_media_duration(video)
    fade_out_start = max(duration - fade_out, 0.0)
    filter_complex = (
        f"[0:a]afade=t=in:st=0:d={fade_in},"
        f"afade=t=out:st={fade_out_start}:d={fade_out}[aout]"
    )
    run_ffmpeg(
        [
            "-y",
            "-i",
            str(video.resolve()),
            "-filter_complex",
            filter_complex,
            "-map",
            "0:v",
            "-map",
            "[aout]",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            str(output),
        ]
    )
    return output


def normalize_audio(
    video: Path,
    output_path: Path,
) -> Path:
    """Normalize the audio loudness of a video."""
    output = ensure_parent(output_path)
    run_ffmpeg(
        [
            "-y",
            "-i",
            str(video.resolve()),
            "-filter:a",
            "loudnorm",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            str(output),
        ]
    )
    return output


def trim_audio(
    audio: Path,
    start: float,
    end: float,
    output_path: Path,
) -> Path:
    """Trim an audio file to a time range."""
    output = ensure_parent(output_path)
    run_ffmpeg(
        [
            "-y",
            "-ss",
            f"{start:.3f}",
            "-to",
            f"{end:.3f}",
            "-i",
            str(audio.resolve()),
            "-c:a",
            "pcm_s16le",
            str(output),
        ]
    )
    return output


def loop_audio(
    audio: Path,
    target_duration: float,
    output_path: Path,
) -> Path:
    """Loop an audio clip until it reaches ``target_duration``."""
    output = ensure_parent(output_path)
    run_ffmpeg(
        [
            "-y",
            "-stream_loop",
            "-1",
            "-i",
            str(audio.resolve()),
            "-t",
            f"{target_duration:.3f}",
            "-c:a",
            "aac",
            str(output),
        ]
    )
    return output


def mix_audio(
    audio_paths: list[Path],
    output_path: Path,
    volumes: list[float] | None = None,
) -> Path:
    """Mix multiple audio files into one track."""
    if not audio_paths:
        raise ValueError("audio_paths must not be empty")
    output = ensure_parent(output_path)
    levels = volumes or [1.0] * len(audio_paths)
    filter_parts = [f"[{index}:a]volume={levels[index]}[a{index}]" for index in range(len(audio_paths))]
    mix_inputs = "".join(f"[a{index}]" for index in range(len(audio_paths)))
    filter_parts.append(f"{mix_inputs}amix=inputs={len(audio_paths)}:duration=longest[aout]")
    args = ["-y"]
    for audio in audio_paths:
        args.extend(["-i", str(audio.resolve())])
    args.extend(
        [
            "-filter_complex",
            ";".join(filter_parts),
            "-map",
            "[aout]",
            "-c:a",
            "aac",
            str(output),
        ]
    )
    run_ffmpeg(args)
    return output
