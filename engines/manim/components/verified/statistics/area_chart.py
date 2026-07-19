"""
AreaChart — line chart with filled area under the curve for cumulative statistics.

Props:
  - title, x_values, y_values, line_color, area_color, area_opacity
"""

from __future__ import annotations

from dataclasses import dataclass, field

from manim import Axes, Polygon, Scene, Text, VGroup

from components.verified.utilities.chart_common import (
    ChartAnimationProps,
    auto_y_range,
    build_chart_axes,
    build_chart_title,
    layout_chart,
    play_area_reveal,
    play_chart_intro,
    play_dots_reveal,
)
from components.verified.wrappers.background_wrapper import BackgroundWrapperProps, add_background_to_scene

COMPONENT_NAME = "area_chart"
COMPONENT_CATEGORY = "statistics"


@dataclass
class AreaChartCard:
    root: VGroup
    title: Text | None
    axes: Axes
    area: Polygon
    line: VGroup
    dots: VGroup


@dataclass
class AreaChartProps(BackgroundWrapperProps):
    title: str = "Cumulative Signups"
    x_values: list[float] = field(default_factory=lambda: [1.0, 2.0, 3.0, 4.0, 5.0, 6.0])
    y_values: list[float] = field(default_factory=lambda: [40.0, 95.0, 150.0, 220.0, 310.0, 420.0])
    line_color: str = "#38BDF8"
    area_color: str = "#38BDF8"
    area_opacity: float = 0.32
    x_range: tuple[float, float, float] | None = None
    y_range: tuple[float, float, float] | None = None
    show_dots: bool = True
    animation: ChartAnimationProps = field(default_factory=ChartAnimationProps)


def _build_area_polygon(axes: Axes, x_values: list[float], y_values: list[float], color: str, opacity: float) -> Polygon:
    points = [axes.c2p(x, y) for x, y in zip(x_values, y_values)]
    points.append(axes.c2p(x_values[-1], 0))
    points.append(axes.c2p(x_values[0], 0))
    return Polygon(
        *points,
        fill_color=color,
        fill_opacity=opacity,
        stroke_width=0,
    )


def build_area_chart(props: AreaChartProps | dict) -> AreaChartCard:
    from videoos_manim.props import merge_props

    resolved = merge_props(AreaChartProps, props, None)
    x_values = resolved.x_values
    y_values = resolved.y_values
    x_min, x_max = min(x_values), max(x_values)
    x_range = resolved.x_range or (x_min - 0.5, x_max + 0.5, 1.0)
    y_range = resolved.y_range or auto_y_range(y_values)

    title = build_chart_title(resolved.title) if resolved.title else None
    axes = build_chart_axes(x_range=x_range, y_range=y_range)
    area = _build_area_polygon(axes, x_values, y_values, resolved.area_color, resolved.area_opacity)
    graph = axes.plot_line_graph(
        x_values,
        y_values,
        line_color=resolved.line_color,
        add_vertex_dots=resolved.show_dots,
        vertex_dot_style={"color": resolved.line_color},
    )
    line = graph["line_graph"]
    dots = graph["vertex_dots"] if resolved.show_dots else VGroup()

    body = VGroup(axes, area, line, dots)
    root = layout_chart(title, body)
    return AreaChartCard(root=root, title=title, axes=axes, area=area, line=line, dots=dots)


def play_area_chart(scene: Scene, card: AreaChartCard, props: AreaChartProps | dict | None = None) -> None:
    from videoos_manim.props import merge_props

    resolved = merge_props(AreaChartProps, props, None)
    anim = resolved.animation
    add_background_to_scene(scene, resolved)
    card.dots.set_opacity(0)
    scene.add(card.area, card.line, card.dots)
    play_chart_intro(scene, title=card.title, axes=card.axes, labels=None, anim=anim)
    play_area_reveal(
        scene,
        card.area,
        card.line,
        run_time=anim.draw_run_time,
        target_opacity=resolved.area_opacity,
    )
    play_dots_reveal(scene, card.dots, run_time=anim.draw_run_time * 0.4, lag_ratio=anim.lag_ratio)


PREVIEW_PROPS = AreaChartProps()

PREVIEW_VARIANTS: dict[str, AreaChartProps] = {
    "default": PREVIEW_PROPS,
    "grid_bg": AreaChartProps(
        title="Session Volume",
        background_style="grid",
        area_color="#A78BFA",
        line_color="#C4B5FD",
        x_values=[1, 2, 3, 4, 5, 6, 7],
        y_values=[18, 24, 31, 29, 38, 44, 52],
    ),
}


def _preview_props() -> AreaChartProps:
    import os

    variant = os.environ.get("VIDEOOS_PREVIEW_VARIANT", "default")
    return PREVIEW_VARIANTS.get(variant, PREVIEW_PROPS)


class PreviewScene(Scene):
    def construct(self) -> None:
        props = _preview_props()
        card = build_area_chart(props)
        play_area_chart(self, card, props)
        self.wait(props.animation.hold_seconds)
