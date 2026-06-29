"""
GlideTo — move a mobject from a start point to an end point with optional fade cross.

Use when repositioning labels, arrows, or shapes across the frame.

Customizable props:
  - start (tuple[float, float, float]): starting center coordinates
  - end (tuple[float, float, float]): ending center coordinates
  - fade_in (bool): fade in at the start of the move
  - run_time (float): move duration
"""

from __future__ import annotations

from dataclasses import dataclass

from manim import FadeIn, Scene

COMPONENT_NAME = "glide_to"
COMPONENT_CATEGORY = "transitions"


@dataclass
class GlideToProps:
    start: tuple[float, float, float] = (-4.0, 0.0, 0.0)
    end: tuple[float, float, float] = (2.0, 1.0, 0.0)
    fade_in: bool = True
    run_time: float = 1.0


def play_glide_to(scene: Scene, mobject, props: GlideToProps | dict | None = None) -> None:
    from videoos_manim.props import merge_props

    resolved = merge_props(GlideToProps, props, None)
    mobject.move_to(resolved.start)
    if resolved.fade_in:
        scene.play(FadeIn(mobject), run_time=resolved.run_time * 0.25)
    scene.play(mobject.animate.move_to(resolved.end), run_time=resolved.run_time)


PREVIEW_PROPS = GlideToProps()


class PreviewScene(Scene):
    def construct(self) -> None:
        from manim import Dot

        dot = Dot(color="#F97316", radius=0.18)
        play_glide_to(self, dot, PREVIEW_PROPS)
        self.wait(0.5)
