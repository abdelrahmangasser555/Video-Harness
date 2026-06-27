"""Pause and silence detection for editing."""

from __future__ import annotations

import re
import subprocess
from pathlib import Path

import librosa

from core.media.ffmpeg_utils import require_ffmpeg
from core.media.video import extract_audio
from core.models.editing import EditingConfig, PauseRegion
from core.models.project import Project
from core.models.transcript import Transcript, TranscriptSegment

_SILENCE_START_RE = re.compile(r"silence_start:\s*([\d.]+)")
_SILENCE_END_RE = re.compile(r"silence_end:\s*([\d.]+)\s*\|\s*silence_duration:\s*([\d.]+)")


def detect_pauses(
    video_path: str | Path,
    settings: EditingConfig | None = None,
    *,
    project: Project | None = None,
) -> list[PauseRegion]:
    """Detect silent regions in ``assembled.mp4`` using FFmpeg silencedetect."""
    config = settings or EditingConfig()
    path = Path(video_path).resolve()
    if not path.is_file():
        raise FileNotFoundError(f"video not found: {path}")

    pauses = _detect_pauses_ffmpeg(path, config)
    if pauses:
        return pauses

    if project is not None:
        audio_path = extract_audio(project, source_path=path)
        return _detect_pauses_librosa(audio_path, config)

    return _detect_pauses_librosa_from_video(path, config)


def _detect_pauses_ffmpeg(video_path: Path, config: EditingConfig) -> list[PauseRegion]:
    ffmpeg = require_ffmpeg()
    noise = config.silence_threshold_db
    duration = config.minimum_pause_duration
    completed = subprocess.run(
        [
            ffmpeg,
            "-hide_banner",
            "-i",
            str(video_path),
            "-af",
            f"silencedetect=noise={noise}dB:d={duration}",
            "-f",
            "null",
            "-",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    return _parse_silencedetect_output(completed.stderr, config)


def _parse_silencedetect_output(stderr: str, config: EditingConfig) -> list[PauseRegion]:
    pauses: list[PauseRegion] = []
    pending_start: float | None = None

    for line in stderr.splitlines():
        start_match = _SILENCE_START_RE.search(line)
        if start_match:
            pending_start = float(start_match.group(1))
            continue

        end_match = _SILENCE_END_RE.search(line)
        if end_match and pending_start is not None:
            end_time = float(end_match.group(1))
            silence_duration = float(end_match.group(2))
            if silence_duration >= config.minimum_pause_duration:
                pauses.append(PauseRegion(start=pending_start, end=end_time))
            pending_start = None

    return pauses


def _detect_pauses_librosa_from_video(video_path: Path, config: EditingConfig) -> list[PauseRegion]:
    ffmpeg = require_ffmpeg()
    import tempfile

    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as temp_file:
        temp_path = Path(temp_file.name)

    completed = subprocess.run(
        [
            ffmpeg,
            "-y",
            "-i",
            str(video_path),
            "-vn",
            "-acodec",
            "pcm_s16le",
            "-ar",
            "44100",
            "-ac",
            "1",
            str(temp_path),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    if completed.returncode != 0:
        temp_path.unlink(missing_ok=True)
        return []

    try:
        return _detect_pauses_librosa(temp_path, config)
    finally:
        temp_path.unlink(missing_ok=True)


def _detect_pauses_librosa(audio_path: Path, config: EditingConfig) -> list[PauseRegion]:
    waveform, sample_rate = librosa.load(str(audio_path), sr=None, mono=True)
    if waveform.size == 0:
        return []

    top_db = abs(config.silence_threshold_db)
    nonsilent_intervals = librosa.effects.split(waveform, top_db=top_db)
    if nonsilent_intervals.size == 0:
        duration = len(waveform) / sample_rate
        if duration >= config.minimum_pause_duration:
            return [PauseRegion(start=0.0, end=duration)]
        return []

    pauses: list[PauseRegion] = []
    previous_end_sample = 0
    for start_sample, _end_sample in nonsilent_intervals:
        if start_sample > previous_end_sample:
            start = previous_end_sample / sample_rate
            end = start_sample / sample_rate
            if end - start >= config.minimum_pause_duration:
                pauses.append(PauseRegion(start=start, end=end))
        previous_end_sample = _end_sample

    total_samples = len(waveform)
    if previous_end_sample < total_samples:
        start = previous_end_sample / sample_rate
        end = total_samples / sample_rate
        if end - start >= config.minimum_pause_duration:
            pauses.append(PauseRegion(start=start, end=end))

    return pauses


def detect_transcript_gaps(
    transcript: Transcript | dict,
    settings: EditingConfig | None = None,
) -> list[PauseRegion]:
    """Detect dead air between transcript speech segments."""
    config = settings or EditingConfig()
    ranges = _speech_ranges(transcript)
    if len(ranges) < 2:
        return []

    gaps: list[PauseRegion] = []
    for index in range(len(ranges) - 1):
        gap_start = ranges[index][1]
        gap_end = ranges[index + 1][0]
        if gap_end - gap_start >= config.minimum_pause_duration:
            gaps.append(PauseRegion(start=gap_start, end=gap_end))
    return gaps


def merge_pause_regions(regions: list[PauseRegion]) -> list[PauseRegion]:
    """Merge overlapping or adjacent pause regions."""
    if not regions:
        return []

    sorted_regions = sorted(regions, key=lambda region: region.start)
    merged: list[PauseRegion] = [sorted_regions[0]]
    for region in sorted_regions[1:]:
        previous = merged[-1]
        if region.start <= previous.end:
            merged[-1] = PauseRegion(start=previous.start, end=max(previous.end, region.end))
        else:
            merged.append(region)
    return merged


def _speech_ranges(transcript: Transcript | dict) -> list[tuple[float, float]]:
    if isinstance(transcript, Transcript):
        segments = transcript.segments
    else:
        segments = transcript.get("segments", [])

    ranges: list[tuple[float, float]] = []
    for segment in segments:
        if isinstance(segment, TranscriptSegment):
            start = segment.start
            end = segment.end
        else:
            start = float(segment["start"])
            end = float(segment["end"])
        if end > start:
            ranges.append((start, end))

    ranges.sort(key=lambda item: item[0])
    return ranges
