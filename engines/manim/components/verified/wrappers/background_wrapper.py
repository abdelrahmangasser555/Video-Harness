"""
BackgroundWrapper — reusable scene background layer (none | solid | grid | dotted).

Mix ``BackgroundWrapperProps`` into any component props dataclass, then call
``add_background_to_scene`` at the start of the play function.

Props (mixed into host component):
  - background_style (str): none | solid | grid | dotted
  - background_color (str): base fill color
  - grid_color (str): grid line color
  - dot_color (str): dotted pattern color
  - dot_spacing (float): spacing for dotted style
"""

from __future__ import annotations

from dataclasses import dataclass

from manim import Scene, VGroup

from components.verified.utilities.backgrounds import BackgroundStyle, build_scene_background

COMPONENT_NAME = "background_wrapper"
COMPONENT_CATEGORY = "wrappers"


@dataclass
class BackgroundWrapperProps:
    background_style: BackgroundStyle = "none"
    background_color: str = "#0F172A"
    grid_color: str = "#334155"
    dot_color: str = "#475569"
    dot_spacing: float = 0.45


def build_background(props: BackgroundWrapperProps) -> VGroup | None:
    """Build a full-frame background mobject from wrapper props."""
    return build_scene_background(
        style=props.background_style,
        color=props.background_color,
        grid_color=props.grid_color,
        dot_color=props.dot_color,
        dot_spacing=props.dot_spacing,
    )


def add_background_to_scene(scene: Scene, props: BackgroundWrapperProps) -> VGroup | None:
    """Add background to scene if style is not ``none``. Returns the mobject."""
    background = build_background(props)
    if background is not None:
        scene.add(background)
    return background
