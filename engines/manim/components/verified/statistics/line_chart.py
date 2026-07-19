"""
LineChart — animated line graph for time-series and trend statistics.

Props:
  - title, x_values, y_values, line_color, show_dots
"""

from __future__ import annotations

from dataclasses import dataclass, field

from manim import Axes, Scene, Text, VGroup

from components.verified.utilities.chart_common import (
    ChartAnimationProps,
    auto_y_range,
    build_chart_axes,
    build_chart_title,
    layout_chart,
    play_chart_intro,
    play_dots_reveal,
    play_line_draw,
)
from components.verified.wrappers.background_wrapper import BackgroundWrapperProps, add_background_to_scene

COMPONENT_NAME = "line_chart"
COMPONENT_CATEGORY = "statistics"


@dataclass
class LineChartCard:
    root: VGroup
    title: Text | None
    axes: Axes
    line: VGroup
    dots: VGroup


@dataclass
class LineChartProps(BackgroundWrapperProps):
    title: str = "Monthly Active Users"
    x_values: list[float] = field(default_factory=lambda: [1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
    y_values: list[float] = field(default_factory=lambda: [120.0, 145.0, 138.0, 172.0, 190.0, 215.0])
    line_color: str = "#38BDF8"
    x_range: tuple[float, float, float] | None = None
    y_range: tuple[float, float, float] | None = None
    show_dots: bool = True
    animation: ChartAnimationProps = field(default_factory=ChartAnimationProps)


def build_line_chart(props: LineChartProps | dict) -> LineChartCard:
    from videoos_manim.props import merge_props

    resolved = merge_props(LineChartProps, props, None)
    x_values = resolved.x_values
    y_values = resolved.y_values
    x_min, x_max = min(x_values), max(x_values)
    x_range = resolved.x_range or (x_min - 0.5, x_max + 0.5, 1.0)
    y_range = resolved.y_range or auto_y_range(y_values)

    title = build_chart_title(resolved.title) if resolved.title else None
    axes = build_chart_axes(x_range=x_range, y_range=y_range)
    graph = axes.plot_line_graph(
        x_values,
        y_values,
        line_color=resolved.line_color,
        add_vertex_dots=resolved.show_dots,
        vertex_dot_style={"color": resolved.line_color},
    )
    line = graph["line_graph"]
    dots = graph["vertex_dots"] if resolved.show_dots else VGroup()

    body = VGroup(axes, line, dots)
    root = layout_chart(title, body)
    return LineChartCard(root=root, title=title, axes=axes, line=line, dots=dots)


def play_line_chart(scene: Scene, card: LineChartCard, props: LineChartProps | dict | None = None) -> None:
    from videoos_manim.props import merge_props

    resolved = merge_props(LineChartProps, props, None)
    anim = resolved.animation
    add_background_to_scene(scene, resolved)
    card.dots.set_opacity(0)
    scene.add(card.line, card.dots)
    play_chart_intro(scene, title=card.title, axes=card.axes, labels=None, anim=anim)
    play_line_draw(scene, card.line, anim.draw_run_time)
    play_dots_reveal(scene, card.dots, run_time=anim.draw_run_time * 0.45, lag_ratio=anim.lag_ratio)


PREVIEW_PROPS = LineChartProps()

PREVIEW_VARIANTS: dict[str, LineChartProps] = {
    "default": PREVIEW_PROPS,
    "growth": LineChartProps(
        title="Conversion Rate Trend",
        background_style="grid",
        line_color="#22C55E",
        x_values=[1, 2, 3, 4, 5, 6, 7, 8],
        y_values=[2.1, 2.4, 2.2, 2.9, 3.1, 3.5, 3.4, 3.9],
    ),
}


def _preview_props() -> LineChartProps:
    import os

    variant = os.environ.get("VIDEOOS_PREVIEW_VARIANT", "default")
    return PREVIEW_VARIANTS.get(variant, PREVIEW_PROPS)


class PreviewScene(Scene):
    def construct(self) -> None:
        props = _preview_props()
        card = build_line_chart(props)
        play_line_chart(self, card, props)
        self.wait(props.animation.hold_seconds)
