"""
JumpIn — bounce-scale entrance for a mobject (wrapper transition).

Use for playful emphasis when a card, icon, or badge appears on screen.

Customizable props:
  - start_scale (float): initial scale before settling to 1.0
  - run_time (float): transition duration
"""

from __future__ import annotations

from dataclasses import dataclass

from manim import Scene, there_and_back

COMPONENT_NAME = "jump_in"
COMPONENT_CATEGORY = "transitions"


@dataclass
class JumpInProps:
    start_scale: float = 0.2
    run_time: float = 0.65


def play_jump_in(scene: Scene, mobject, props: JumpInProps | dict | None = None) -> None:
    from videoos_manim.props import merge_props

    resolved = merge_props(JumpInProps, props, None)
    mobject.scale(resolved.start_scale)
    scene.add(mobject)
    scene.play(
        mobject.animate.scale(1 / resolved.start_scale),
        run_time=resolved.run_time,
        rate_func=there_and_back,
    )


PREVIEW_PROPS = JumpInProps()


class PreviewScene(Scene):
    def construct(self) -> None:
        from manim import RoundedRectangle

        card = RoundedRectangle(width=3.5, height=2.0, corner_radius=0.2, color="#A855F7")
        play_jump_in(self, card, PREVIEW_PROPS)
        self.wait(0.6)
