"""Edit decision construction."""

from __future__ import annotations

import json
from pathlib import Path

from core.models.editing import EditDecision, EditingConfig, FillerWord, PauseRegion
from core.models.project import Project
from core.models.transcript import Transcript

PROTECTED_SEGMENT_TYPES = frozenset(
    {
        "branding",
        "animation",
        "intro",
        "outro",
    }
)


def build_edit_decisions(
    pauses: list[PauseRegion],
    fillers: list[FillerWord],
    transcript: Transcript | dict,
    duration: float,
    settings: EditingConfig | None = None,
    project: Project | None = None,
) -> list[EditDecision]:
    """Merge pause and filler detections into conservative removal decisions."""
    config = settings or EditingConfig()
    protected = _protected_ranges(duration, config, project)
    decisions: list[EditDecision] = []

    for pause in pauses:
        if pause.duration < config.minimum_pause_duration:
            continue
        if pause.duration > config.maximum_cut_duration:
            continue
        interval = _clip_interval(pause.start, pause.end, protected)
        if interval is None:
            continue
        decisions.append(
            EditDecision(
                type="remove",
                start=interval[0],
                end=interval[1],
                reason="pause",
            )
        )

    for filler in fillers:
        start = max(0.0, filler.start - config.filler_padding_seconds)
        end = min(duration, filler.end + config.filler_padding_seconds)
        if end <= start:
            continue
        if end - start > config.maximum_cut_duration:
            continue
        interval = _clip_interval(start, end, protected)
        if interval is None:
            continue
        decisions.append(
            EditDecision(
                type="remove",
                start=interval[0],
                end=interval[1],
                reason="filler",
            )
        )

    merged = _merge_decisions(decisions)
    return _filter_transcript_overlap(merged, transcript, duration)


def _protected_ranges(
    duration: float,
    config: EditingConfig,
    project: Project | None,
) -> list[tuple[float, float]]:
    protected: list[tuple[float, float]] = []
    if config.intro_protected_seconds > 0:
        protected.append((0.0, min(duration, config.intro_protected_seconds)))
    if config.outro_protected_seconds > 0 and duration > 0:
        protected.append((max(0.0, duration - config.outro_protected_seconds), duration))

    if project is not None:
        segments_path = project.out_dir / "scene_segments.json"
        if segments_path.is_file():
            payload = json.loads(segments_path.read_text(encoding="utf-8"))
            for segment in payload:
                segment_type = str(segment.get("type", "")).lower()
                if segment_type in PROTECTED_SEGMENT_TYPES:
                    protected.append((float(segment["start"]), float(segment["end"])))

    return _merge_intervals(protected)


def _clip_interval(
    start: float,
    end: float,
    protected_ranges: list[tuple[float, float]],
) -> tuple[float, float] | None:
    if end <= start:
        return None
    for protected_start, protected_end in protected_ranges:
        if _intervals_overlap(start, end, protected_start, protected_end):
            return None
    return (start, end)


def _filter_transcript_overlap(
    decisions: list[EditDecision],
    transcript: Transcript | dict,
    duration: float,
) -> list[EditDecision]:
    if not decisions:
        return []

    speech_ranges = _speech_ranges(transcript, duration)
    filtered: list[EditDecision] = []
    for decision in decisions:
        if decision.reason == "filler":
            filtered.append(decision)
            continue
        if _pause_is_between_speech(decision, speech_ranges):
            filtered.append(decision)
    return filtered


def _speech_ranges(transcript: Transcript | dict, duration: float) -> list[tuple[float, float]]:
    if isinstance(transcript, Transcript):
        segments = transcript.segments
    else:
        segments = transcript.get("segments", [])

    ranges: list[tuple[float, float]] = []
    for segment in segments:
        if isinstance(segment, dict):
            start = float(segment["start"])
            end = float(segment["end"])
        else:
            start = segment.start
            end = segment.end
        if end > start:
            ranges.append((start, end))
    if not ranges and duration > 0:
        return [(0.0, duration)]
    return _merge_intervals(ranges)


def _pause_is_between_speech(
    decision: EditDecision,
    speech_ranges: list[tuple[float, float]],
) -> bool:
    pause_midpoint = (decision.start + decision.end) / 2.0
    for index, (speech_start, speech_end) in enumerate(speech_ranges):
        if speech_start <= pause_midpoint <= speech_end:
            return False
        if index == 0 and pause_midpoint < speech_start:
            return True
        if index > 0:
            previous_end = speech_ranges[index - 1][1]
            if previous_end <= pause_midpoint <= speech_start:
                return True
    if speech_ranges and pause_midpoint > speech_ranges[-1][1]:
        return True
    return bool(speech_ranges)


def _merge_decisions(decisions: list[EditDecision]) -> list[EditDecision]:
    if not decisions:
        return []

    sorted_decisions = sorted(decisions, key=lambda item: (item.start, item.end))
    merged: list[EditDecision] = [sorted_decisions[0]]

    for decision in sorted_decisions[1:]:
        previous = merged[-1]
        if decision.start <= previous.end:
            merged[-1] = EditDecision(
                type="remove",
                start=previous.start,
                end=max(previous.end, decision.end),
                reason=previous.reason if previous.reason == decision.reason else "pause",
            )
        else:
            merged.append(decision)
    return merged


def _merge_intervals(intervals: list[tuple[float, float]]) -> list[tuple[float, float]]:
    if not intervals:
        return []
    sorted_intervals = sorted(intervals, key=lambda item: item[0])
    merged = [sorted_intervals[0]]
    for start, end in sorted_intervals[1:]:
        previous_start, previous_end = merged[-1]
        if start <= previous_end:
            merged[-1] = (previous_start, max(previous_end, end))
        else:
            merged.append((start, end))
    return merged


def _intervals_overlap(
    start_a: float,
    end_a: float,
    start_b: float,
    end_b: float,
) -> bool:
    return start_a < end_b and start_b < end_a
