"""
LabeledArrow — arrow with a text label above the shaft.

Use in diagrams, flow explanations, and cause-effect visuals.

Customizable props:
  - start (tuple[float, float, float]): arrow tail position
  - end (tuple[float, float, float]): arrow tip position
  - label (str): text displayed near the arrow
  - color (str): arrow and label color
  - buff (float): label offset from arrow center
"""

from __future__ import annotations

from dataclasses import dataclass

from manim import Arrow, FadeIn, Scene, VGroup

from components.verified.utilities.rtl_text import make_text

COMPONENT_NAME = "labeled_arrow"
COMPONENT_CATEGORY = "shapes"


@dataclass
class LabeledArrowProps:
    start: tuple[float, float, float] = (-2.5, -0.5, 0.0)
    end: tuple[float, float, float] = (2.5, 1.0, 0.0)
    label: str = "leads to"
    color: str = "#38BDF8"
    buff: float = 0.25


def build_labeled_arrow(props: LabeledArrowProps | dict) -> VGroup:
    from videoos_manim.props import merge_props

    resolved = merge_props(LabeledArrowProps, props, None)
    arrow = Arrow(resolved.start, resolved.end, color=resolved.color, buff=0.1)
    label = make_text(resolved.label, font_size=28, color=resolved.color)
    label.next_to(arrow, direction=arrow.get_unit_vector(), buff=resolved.buff)
    return VGroup(arrow, label)


PREVIEW_PROPS = LabeledArrowProps(label="next step")

PREVIEW_VARIANTS: dict[str, LabeledArrowProps] = {
    "default": PREVIEW_PROPS,
    "arabic": LabeledArrowProps(label="الخطوة التالية"),
}


def _preview_props() -> LabeledArrowProps:
    import os

    variant = os.environ.get("VIDEOOS_PREVIEW_VARIANT", "default")
    return PREVIEW_VARIANTS.get(variant, PREVIEW_PROPS)


class PreviewScene(Scene):
    def construct(self) -> None:
        group = build_labeled_arrow(_preview_props())
        self.play(FadeIn(group), run_time=0.7)
        self.wait(0.6)
