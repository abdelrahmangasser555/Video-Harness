"""
ScatterPlot — animated scatter plot for correlation and distribution analysis.

Props:
  - title, points (list of {x, y}), dot_color, dot_radius
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from manim import Axes, Dot, Scene, Text, VGroup

from components.verified.utilities.chart_common import (
    ChartAnimationProps,
    auto_y_range,
    build_chart_axes,
    build_chart_title,
    layout_chart,
    play_chart_intro,
    play_dots_reveal,
)
from components.verified.wrappers.background_wrapper import BackgroundWrapperProps, add_background_to_scene

COMPONENT_NAME = "scatter_plot"
COMPONENT_CATEGORY = "statistics"


@dataclass
class ScatterPlotCard:
    root: VGroup
    title: Text | None
    axes: Axes
    dots: VGroup


@dataclass
class ScatterPlotProps(BackgroundWrapperProps):
    title: str = "Height vs Weight Sample"
    points: list[dict[str, float]] = field(
        default_factory=lambda: [
            {"x": 1.2, "y": 3.1},
            {"x": 1.8, "y": 4.0},
            {"x": 2.4, "y": 4.8},
            {"x": 2.9, "y": 5.6},
            {"x": 3.5, "y": 6.2},
            {"x": 4.1, "y": 7.0},
            {"x": 4.8, "y": 7.8},
            {"x": 5.2, "y": 8.1},
        ]
    )
    dot_color: str = "#F472B6"
    dot_radius: float = 0.07
    x_range: tuple[float, float, float] | None = None
    y_range: tuple[float, float, float] | None = None
    animation: ChartAnimationProps = field(default_factory=ChartAnimationProps)


def _parse_points(points: list[dict[str, Any]]) -> tuple[list[float], list[float]]:
    xs = [float(point["x"]) for point in points]
    ys = [float(point["y"]) for point in points]
    return xs, ys


def build_scatter_plot(props: ScatterPlotProps | dict) -> ScatterPlotCard:
    from videoos_manim.props import merge_props

    resolved = merge_props(ScatterPlotProps, props, None)
    xs, ys = _parse_points(resolved.points)
    x_min, x_max = min(xs), max(xs)
    y_min, y_max = min(ys), max(ys)
    x_range = resolved.x_range or (x_min - 0.5, x_max + 0.5, 1.0)
    y_range = resolved.y_range or auto_y_range(ys)

    title = build_chart_title(resolved.title) if resolved.title else None
    axes = build_chart_axes(x_range=x_range, y_range=y_range)
    dots = VGroup(
        *[
            Dot(axes.c2p(x, y), radius=resolved.dot_radius, color=resolved.dot_color)
            for x, y in zip(xs, ys)
        ]
    )

    body = VGroup(axes, dots)
    root = layout_chart(title, body)
    return ScatterPlotCard(root=root, title=title, axes=axes, dots=dots)


def play_scatter_plot(scene: Scene, card: ScatterPlotCard, props: ScatterPlotProps | dict | None = None) -> None:
    from videoos_manim.props import merge_props

    resolved = merge_props(ScatterPlotProps, props, None)
    anim = resolved.animation
    add_background_to_scene(scene, resolved)
    card.dots.set_opacity(0)
    scene.add(card.dots)
    play_chart_intro(scene, title=card.title, axes=card.axes, labels=None, anim=anim)
    play_dots_reveal(scene, card.dots, run_time=anim.draw_run_time, lag_ratio=anim.lag_ratio)


PREVIEW_PROPS = ScatterPlotProps()

PREVIEW_VARIANTS: dict[str, ScatterPlotProps] = {
    "default": PREVIEW_PROPS,
    "grid_bg": ScatterPlotProps(
        title="Latency vs Throughput",
        background_style="grid",
        dot_color="#22C55E",
        points=[
            {"x": 10, "y": 88},
            {"x": 20, "y": 82},
            {"x": 30, "y": 76},
            {"x": 40, "y": 70},
            {"x": 50, "y": 64},
            {"x": 60, "y": 58},
            {"x": 70, "y": 52},
        ],
    ),
}


def _preview_props() -> ScatterPlotProps:
    import os

    variant = os.environ.get("VIDEOOS_PREVIEW_VARIANT", "default")
    return PREVIEW_VARIANTS.get(variant, PREVIEW_PROPS)


class PreviewScene(Scene):
    def construct(self) -> None:
        props = _preview_props()
        card = build_scatter_plot(props)
        play_scatter_plot(self, card, props)
        self.wait(props.animation.hold_seconds)
