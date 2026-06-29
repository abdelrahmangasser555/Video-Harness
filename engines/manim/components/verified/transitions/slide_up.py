"""
SlideUp — enter a mobject from below with a fade (wrapper transition).

Use when bringing UI blocks, labels, or shapes onto the canvas from the bottom.

Customizable props:
  - shift (float): how far below the target position to start
  - run_time (float): transition duration
"""

from __future__ import annotations

from dataclasses import dataclass

from manim import DOWN, FadeIn, Scene

COMPONENT_NAME = "slide_up"
COMPONENT_CATEGORY = "transitions"


@dataclass
class SlideUpProps:
    shift: float = 0.6
    run_time: float = 0.55


def play_slide_up(scene: Scene, mobject, props: SlideUpProps | dict | None = None) -> None:
    from videoos_manim.props import merge_props

    resolved = merge_props(SlideUpProps, props, None)
    scene.play(FadeIn(mobject, shift=DOWN * resolved.shift), run_time=resolved.run_time)


PREVIEW_PROPS = SlideUpProps()


class PreviewScene(Scene):
    def construct(self) -> None:
        from manim import Square

        block = Square(side_length=2.0, color="#22C55E")
        play_slide_up(self, block, PREVIEW_PROPS)
        self.wait(0.6)
