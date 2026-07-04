"""
TimedReveal — schedule Manim Write/FadeIn animations by absolute time or even sequential gaps.

Used by list/table components when items must appear at specific seconds or in order.

Functions:
  - play_timed_writes(scene, entries, ...) — absolute ``at_seconds`` from scene start
  - play_timed_fades(scene, entries, ...) — same scheduling with FadeIn
  - play_sequential_writes(scene, mobjects, ...) — even gaps between Write animations
  - play_sequential_reveals(scene, mobjects, ...) — Write or FadeIn per mobject type
  - play_timed_reveals(scene, entries, ...) — timed Write/FadeIn mix
  - play_sequential_fades(scene, mobjects, ...) — even gaps between FadeIn animations
"""

from __future__ import annotations

from dataclasses import dataclass

from manim import DOWN, FadeIn, Group, ImageMobject, Mobject, Scene, UP, Write

from components.verified.utilities.image_display import uses_fade_in


def play_content_reveal(scene: Scene, mobject: Mobject, run_time: float) -> None:
    """Write text-like mobjects; FadeIn images and Groups that contain images."""
    if uses_fade_in(mobject):
        scene.play(FadeIn(mobject), run_time=run_time)
    else:
        scene.play(Write(mobject), run_time=run_time)


@dataclass
class TimedWriteEntry:
    """One mobject scheduled for Write at a specific elapsed second."""

    mobject: Mobject
    at_seconds: float
    run_time: float = 0.55


def play_timed_writes(
    scene: Scene,
    entries: list[TimedWriteEntry],
    *,
    sort_by_time: bool = True,
    from_scene_start: bool = False,
) -> None:
    """Reveal mobjects at explicit timestamps.

    When ``from_scene_start`` is True, ``at_seconds`` is measured from the start of
    the scene (wall-clock). Otherwise timestamps are relative to the start of this call.
    """
    ordered = sorted(entries, key=lambda entry: entry.at_seconds) if sort_by_time else entries
    elapsed = 0.0
    for entry in ordered:
        if from_scene_start:
            wait_duration = max(entry.at_seconds - scene.time, 0.0)
        else:
            wait_duration = max(entry.at_seconds - elapsed, 0.0)
        if wait_duration > 0:
            scene.wait(wait_duration)
        scene.play(Write(entry.mobject), run_time=entry.run_time)
        if from_scene_start:
            elapsed = scene.time
        else:
            elapsed = entry.at_seconds + entry.run_time


def play_timed_fades(
    scene: Scene,
    entries: list[TimedWriteEntry],
    *,
    sort_by_time: bool = True,
    shift: tuple[float, float, float] = (0.0, -0.12, 0.0),
    from_scene_start: bool = False,
) -> None:
    """Reveal mobjects with FadeIn at explicit timestamps.

    When ``from_scene_start`` is True, ``at_seconds`` is measured from the start of
    the scene (wall-clock). Otherwise timestamps are relative to the start of this call.
    """
    ordered = sorted(entries, key=lambda entry: entry.at_seconds) if sort_by_time else entries
    elapsed = 0.0
    shift_vec = UP * shift[1] if shift[1] < 0 else DOWN * abs(shift[1])
    for entry in ordered:
        if from_scene_start:
            wait_duration = max(entry.at_seconds - scene.time, 0.0)
        else:
            wait_duration = max(entry.at_seconds - elapsed, 0.0)
        if wait_duration > 0:
            scene.wait(wait_duration)
        scene.play(FadeIn(entry.mobject, shift=shift_vec), run_time=entry.run_time)
        if from_scene_start:
            elapsed = scene.time
        else:
            elapsed = entry.at_seconds + entry.run_time


def play_sequential_writes(
    scene: Scene,
    mobjects: list[Mobject],
    *,
    write_run_time: float = 0.55,
    gap: float = 0.35,
) -> None:
    """Reveal mobjects one after another with a fixed pause between each."""
    for index, mob in enumerate(mobjects):
        scene.play(Write(mob), run_time=write_run_time)
        if index < len(mobjects) - 1 and gap > 0:
            scene.wait(gap)


def play_sequential_reveals(
    scene: Scene,
    mobjects: list[Mobject],
    *,
    reveal_run_time: float = 0.55,
    gap: float = 0.35,
) -> None:
    """Reveal mixed text/image mobjects sequentially."""
    for index, mob in enumerate(mobjects):
        play_content_reveal(scene, mob, reveal_run_time)
        if index < len(mobjects) - 1 and gap > 0:
            scene.wait(gap)


def play_timed_reveals(
    scene: Scene,
    entries: list[TimedWriteEntry],
    *,
    sort_by_time: bool = True,
    from_scene_start: bool = False,
) -> None:
    """Reveal mixed mobjects at explicit timestamps."""
    ordered = sorted(entries, key=lambda entry: entry.at_seconds) if sort_by_time else entries
    elapsed = 0.0
    for entry in ordered:
        if from_scene_start:
            wait_duration = max(entry.at_seconds - scene.time, 0.0)
        else:
            wait_duration = max(entry.at_seconds - elapsed, 0.0)
        if wait_duration > 0:
            scene.wait(wait_duration)
        play_content_reveal(scene, entry.mobject, entry.run_time)
        if from_scene_start:
            elapsed = scene.time
        else:
            elapsed = entry.at_seconds + entry.run_time


def play_sequential_fades(
    scene: Scene,
    mobjects: list[Mobject],
    *,
    fade_run_time: float = 0.6,
    gap: float = 0.4,
    shift: tuple[float, float, float] = (0.0, -0.1, 0.0),
) -> None:
    """Fade in mobjects one after another with a fixed pause between each."""
    shift_vec = UP * shift[1] if shift[1] < 0 else DOWN * abs(shift[1])
    for index, mob in enumerate(mobjects):
        scene.play(FadeIn(mob, shift=shift_vec), run_time=fade_run_time)
        if index < len(mobjects) - 1 and gap > 0:
            scene.wait(gap)
