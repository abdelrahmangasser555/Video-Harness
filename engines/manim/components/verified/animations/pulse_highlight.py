"""
PulseHighlight — quick scale pulse to draw attention to an existing mobject.

Use after revealing a shape, label, or region that should pop briefly.

Customizable props:
  - scale_factor (float): peak scale multiplier during pulse
  - run_time (float): total pulse duration
  - pulse_count (int): number of up-down cycles (1 = single pulse)
"""

from __future__ import annotations

from dataclasses import dataclass

from manim import Scene, there_and_back

COMPONENT_NAME = "pulse_highlight"
COMPONENT_CATEGORY = "animations"


@dataclass
class PulseHighlightProps:
    scale_factor: float = 1.12
    run_time: float = 0.6
    pulse_count: int = 1


def play_pulse_highlight(scene: Scene, mobject, props: PulseHighlightProps | dict | None = None) -> None:
    from videoos_manim.props import merge_props

    resolved = merge_props(PulseHighlightProps, props, None)
    per_pulse = resolved.run_time / max(resolved.pulse_count, 1)
    for _ in range(resolved.pulse_count):
        scene.play(
            mobject.animate.scale(resolved.scale_factor),
            rate_func=there_and_back,
            run_time=per_pulse,
        )


PREVIEW_PROPS = PulseHighlightProps()


class PreviewScene(Scene):
    def construct(self) -> None:
        from manim import Circle

        shape = Circle(radius=1.2, color="#3B82F6", fill_opacity=0.35)
        self.add(shape)
        play_pulse_highlight(self, shape, PREVIEW_PROPS)
        self.wait(0.5)
