"""
BarChart — animated vertical bar chart for categorical statistics.

Props:
  - title, categories, values, colors
  - y_range (optional auto), bar_width, show_value_labels
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from manim import Axes, Scene, Text, UP, VGroup

from components.verified.utilities.chart_common import (
    ChartAnimationProps,
    auto_y_range,
    build_chart_axes,
    build_chart_title,
    layout_chart,
    make_bar_rect,
    make_category_labels,
    pick_colors,
    play_bars_rise,
    play_chart_intro,
    play_fade_labels,
    prepare_bar_rise,
)
from components.verified.utilities.rtl_text import make_text
from components.verified.wrappers.background_wrapper import BackgroundWrapperProps, add_background_to_scene

COMPONENT_NAME = "bar_chart"
COMPONENT_CATEGORY = "statistics"


@dataclass
class BarChartCard:
    root: VGroup
    title: Text | None
    axes: Axes
    bars: VGroup
    labels: VGroup
    value_labels: VGroup


@dataclass
class BarChartProps(BackgroundWrapperProps):
    title: str = "Quarterly Revenue"
    categories: list[str] = field(default_factory=lambda: ["Q1", "Q2", "Q3", "Q4"])
    values: list[float] = field(default_factory=lambda: [42.0, 58.0, 51.0, 73.0])
    colors: list[str] = field(default_factory=list)
    y_range: tuple[float, float, float] | None = None
    bar_width: float = 0.55
    show_value_labels: bool = True
    animation: ChartAnimationProps = field(default_factory=ChartAnimationProps)


def build_bar_chart(props: BarChartProps | dict) -> BarChartCard:
    from videoos_manim.props import merge_props

    resolved = merge_props(BarChartProps, props, None)
    count = len(resolved.values)
    categories = resolved.categories[:count] if resolved.categories else [f"Item {i + 1}" for i in range(count)]
    colors = pick_colors(count, resolved.colors or None)
    y_range = resolved.y_range or auto_y_range(resolved.values)

    title = build_chart_title(resolved.title) if resolved.title else None
    axes = build_chart_axes(
        x_range=(0, max(count, 1), 1),
        y_range=y_range,
    )
    bars = VGroup(
        *[make_bar_rect(axes, index, value, color, bar_width=resolved.bar_width) for index, (value, color) in enumerate(zip(resolved.values, colors))]
    )
    labels = make_category_labels(axes, categories)

    value_labels = VGroup()
    if resolved.show_value_labels:
        for index, value in enumerate(resolved.values):
            label = make_text(f"{value:g}", font_size=20, color="#E2E8F0")
            label.next_to(bars[index], UP, buff=0.12)
            value_labels.add(label)

    body = VGroup(axes, bars, labels, value_labels)
    root = layout_chart(title, body)
    return BarChartCard(root=root, title=title, axes=axes, bars=bars, labels=labels, value_labels=value_labels)


def play_bar_chart(scene: Scene, card: BarChartCard, props: BarChartProps | dict | None = None) -> None:
    from videoos_manim.props import merge_props

    resolved = merge_props(BarChartProps, props, None)
    anim = resolved.animation
    add_background_to_scene(scene, resolved)

    target_heights = [prepare_bar_rise(bar, card.axes, index) for index, bar in enumerate(card.bars)]
    scene.add(card.bars)

    play_chart_intro(scene, title=card.title, axes=card.axes, labels=card.labels, anim=anim)
    play_bars_rise(scene, card.bars, target_heights, run_time=anim.draw_run_time, lag_ratio=anim.lag_ratio)
    play_fade_labels(scene, card.value_labels, anim.title_run_time)


PREVIEW_PROPS = BarChartProps()

PREVIEW_VARIANTS: dict[str, BarChartProps] = {
    "default": PREVIEW_PROPS,
    "grid_bg": BarChartProps(
        title="Team Performance",
        background_style="grid",
        categories=["Design", "Engineering", "Marketing", "Sales"],
        values=[68, 84, 55, 91],
    ),
}


def _preview_props() -> BarChartProps:
    import os

    variant = os.environ.get("VIDEOOS_PREVIEW_VARIANT", "default")
    return PREVIEW_VARIANTS.get(variant, PREVIEW_PROPS)


class PreviewScene(Scene):
    def construct(self) -> None:
        props = _preview_props()
        card = build_bar_chart(props)
        play_bar_chart(self, card, props)
        self.wait(props.animation.hold_seconds)
