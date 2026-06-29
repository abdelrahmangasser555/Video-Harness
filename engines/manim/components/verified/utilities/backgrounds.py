"""
Scene backgrounds — solid, grid, and dotted fills behind Manim compositions.

Use with title cards, explainers, and any scene that needs a styled canvas.

Functions:
  - build_scene_background(style, color, ...) -> Mobject | None
"""

from __future__ import annotations

from typing import Literal

import numpy as np
from manim import Dot, NumberPlane, Rectangle, VGroup, config

BackgroundStyle = Literal["none", "solid", "grid", "dotted"]

COMPONENT_NAME = "backgrounds"
COMPONENT_CATEGORY = "utilities"


def build_scene_background(
    *,
    style: BackgroundStyle = "solid",
    color: str = "#0F172A",
    grid_color: str = "#334155",
    dot_color: str = "#475569",
    dot_spacing: float = 0.45,
    dot_radius: float = 0.028,
    grid_step: float = 1.0,
    grid_opacity: float = 0.35,
) -> VGroup | Rectangle | None:
    """Build a full-frame background mobject."""
    if style == "none":
        return None

    width = config.frame_width
    height = config.frame_height

    if style == "solid":
        return Rectangle(
            width=width,
            height=height,
            fill_color=color,
            fill_opacity=1.0,
            stroke_width=0,
        )

    base = Rectangle(
        width=width,
        height=height,
        fill_color=color,
        fill_opacity=1.0,
        stroke_width=0,
    )

    if style == "grid":
        x_half = width / 2
        y_half = height / 2
        plane = NumberPlane(
            x_range=[-x_half, x_half, grid_step],
            y_range=[-y_half, y_half, grid_step],
            x_length=width,
            y_length=height,
            background_line_style={
                "stroke_color": grid_color,
                "stroke_width": 1,
                "stroke_opacity": grid_opacity,
            },
            axis_config={"stroke_opacity": 0},
            faded_line_ratio=0,
        )
        return VGroup(base, plane)

    if style == "dotted":
        x_half = width / 2
        y_half = height / 2
        xs = np.arange(-x_half + dot_spacing, x_half, dot_spacing)
        ys = np.arange(-y_half + dot_spacing, y_half, dot_spacing)
        dots = VGroup(
            *[
                Dot(point=[float(x), float(y), 0.0], radius=dot_radius, color=dot_color)
                for x in xs
                for y in ys
            ]
        )
        dots.set_opacity(0.55)
        return VGroup(base, dots)

    raise ValueError(f"unknown background style: {style}")
