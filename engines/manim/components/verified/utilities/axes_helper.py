"""
AxesHelper — build a styled Manim Axes graph with sensible defaults.

Use as the base for plots, calculus visuals, and data-driven animations.

Customizable props:
  - x_range (tuple): passed to Axes x_range
  - y_range (tuple): passed to Axes y_range
  - x_length (float): horizontal axis length on screen
  - y_length (float): vertical axis length on screen
  - axis_color (str): axis stroke color
  - include_numbers (bool): show axis numbers
"""

from __future__ import annotations

from dataclasses import dataclass

from manim import Axes

COMPONENT_NAME = "axes_helper"
COMPONENT_CATEGORY = "utilities"


@dataclass
class AxesHelperProps:
    x_range: tuple[float, float, float] = (-1, 5, 1)
    y_range: tuple[float, float, float] = (-1, 5, 1)
    x_length: float = 8.0
    y_length: float = 4.5
    axis_color: str = "#94A3B8"
    include_numbers: bool = True


def build_axes(props: AxesHelperProps | dict | None = None) -> Axes:
    from videoos_manim.props import merge_props

    resolved = merge_props(AxesHelperProps, props, None)
    axes = Axes(
        x_range=resolved.x_range,
        y_range=resolved.y_range,
        x_length=resolved.x_length,
        y_length=resolved.y_length,
        axis_config={"color": resolved.axis_color},
    )
    if resolved.include_numbers:
        axes.add_coordinates()
    return axes
