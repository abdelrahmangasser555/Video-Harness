"""
ComboChart — bar chart with overlaid trend line for dual-metric statistical analysis.

Props:
  - title, categories, bar_values, line_values, bar_color, line_color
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
    make_bar_rect,
    make_category_labels,
    play_bars_rise,
    play_chart_intro,
    play_dots_reveal,
    play_line_draw,
    prepare_bar_rise,
)
from components.verified.wrappers.background_wrapper import BackgroundWrapperProps, add_background_to_scene

COMPONENT_NAME = "combo_chart"
COMPONENT_CATEGORY = "statistics"


@dataclass
class ComboChartCard:
    root: VGroup
    title: Text | None
    axes: Axes
    bars: VGroup
    line: VGroup
    dots: VGroup
    labels: VGroup


@dataclass
class ComboChartProps(BackgroundWrapperProps):
    title: str = "Sales vs Growth Rate"
    categories: list[str] = field(default_factory=lambda: ["Jan", "Feb", "Mar", "Apr", "May", "Jun"])
    bar_values: list[float] = field(default_factory=lambda: [48.0, 52.0, 49.0, 61.0, 58.0, 67.0])
    line_values: list[float] = field(default_factory=lambda: [2.1, 2.4, 2.0, 3.2, 2.9, 3.6])
    bar_color: str = "#38BDF8"
    line_color: str = "#FBBF24"
    y_range: tuple[float, float, float] | None = None
    bar_width: float = 0.52
    animation: ChartAnimationProps = field(default_factory=ChartAnimationProps)


def build_combo_chart(props: ComboChartProps | dict) -> ComboChartCard:
    from videoos_manim.props import merge_props

    resolved = merge_props(ComboChartProps, props, None)
    count = len(resolved.bar_values)
    categories = resolved.categories[:count] if resolved.categories else [f"M{i + 1}" for i in range(count)]
    line_values = resolved.line_values[:count]
    if len(line_values) < count:
        line_values = line_values + [line_values[-1]] * (count - len(line_values))

    # Scale line values into bar axis space for overlay.
    bar_max = max(resolved.bar_values) or 1.0
    line_max = max(line_values) or 1.0
    scaled_line = [value / line_max * bar_max for value in line_values]

    y_range = resolved.y_range or auto_y_range(resolved.bar_values)
    title = build_chart_title(resolved.title) if resolved.title else None
    axes = build_chart_axes(x_range=(0, max(count, 1), 1), y_range=y_range)
    bars = VGroup(
        *[
            make_bar_rect(axes, index, value, resolved.bar_color, bar_width=resolved.bar_width)
            for index, value in enumerate(resolved.bar_values)
        ]
    )
    x_points = [index + 0.5 for index in range(count)]
    graph = axes.plot_line_graph(
        x_points,
        scaled_line,
        line_color=resolved.line_color,
        add_vertex_dots=True,
        vertex_dot_style={"color": resolved.line_color},
    )
    line = graph["line_graph"]
    dots = graph["vertex_dots"]
    labels = make_category_labels(axes, categories)

    body = VGroup(axes, bars, line, dots, labels)
    root = layout_chart(title, body)
    return ComboChartCard(root=root, title=title, axes=axes, bars=bars, line=line, dots=dots, labels=labels)


def play_combo_chart(scene: Scene, card: ComboChartCard, props: ComboChartProps | dict | None = None) -> None:
    from videoos_manim.props import merge_props

    resolved = merge_props(ComboChartProps, props, None)
    anim = resolved.animation
    add_background_to_scene(scene, resolved)
    card.dots.set_opacity(0)
    target_heights = [prepare_bar_rise(bar, card.axes, index) for index, bar in enumerate(card.bars)]
    scene.add(card.bars, card.line, card.dots)

    play_chart_intro(scene, title=card.title, axes=card.axes, labels=card.labels, anim=anim)
    play_bars_rise(scene, card.bars, target_heights, run_time=anim.draw_run_time, lag_ratio=anim.lag_ratio)
    play_line_draw(scene, card.line, anim.draw_run_time * 0.9)
    play_dots_reveal(scene, card.dots, run_time=anim.draw_run_time * 0.4, lag_ratio=anim.lag_ratio)


PREVIEW_PROPS = ComboChartProps()

PREVIEW_VARIANTS: dict[str, ComboChartProps] = {
    "default": PREVIEW_PROPS,
    "grid_bg": ComboChartProps(
        title="Units Sold vs Margin",
        background_style="grid",
        categories=["W1", "W2", "W3", "W4", "W5"],
        bar_values=[120, 138, 131, 155, 162],
        line_values=[18, 19, 17, 21, 22],
        bar_color="#22C55E",
        line_color="#F472B6",
    ),
}


def _preview_props() -> ComboChartProps:
    import os

    variant = os.environ.get("VIDEOOS_PREVIEW_VARIANT", "default")
    return PREVIEW_VARIANTS.get(variant, PREVIEW_PROPS)


class PreviewScene(Scene):
    def construct(self) -> None:
        props = _preview_props()
        card = build_combo_chart(props)
        play_combo_chart(self, card, props)
        self.wait(props.animation.hold_seconds)
