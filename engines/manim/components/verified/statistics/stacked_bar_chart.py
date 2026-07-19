"""
StackedBarChart — stacked bars for part-to-whole comparisons across categories.

Props:
  - title, categories, series (list of {name, values})
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

from manim import Axes, DOWN, LEFT, Rectangle, RIGHT, Scene, Text, VGroup

from components.verified.utilities.chart_common import (
    ChartAnimationProps,
    CHART_BAR_FILL_OPACITY,
    auto_y_range,
    build_chart_axes,
    build_chart_title,
    layout_chart,
    make_category_labels,
    pick_colors,
    play_bars_rise,
    play_chart_intro,
    play_fade_labels,
    prepare_segment_rise,
)
from components.verified.utilities.rtl_text import make_text
from components.verified.wrappers.background_wrapper import BackgroundWrapperProps, add_background_to_scene

COMPONENT_NAME = "stacked_bar_chart"
COMPONENT_CATEGORY = "statistics"


@dataclass
class StackedBarChartCard:
    root: VGroup
    title: Text | None
    axes: Axes
    stacks: VGroup
    labels: VGroup
    legend: VGroup


@dataclass
class StackedBarChartProps(BackgroundWrapperProps):
    title: str = "Revenue by Segment"
    categories: list[str] = field(default_factory=lambda: ["2021", "2022", "2023", "2024"])
    series: list[dict[str, Any]] = field(
        default_factory=lambda: [
            {"name": "Product", "values": [32, 38, 41, 45]},
            {"name": "Services", "values": [18, 22, 24, 28]},
            {"name": "Support", "values": [8, 9, 10, 11]},
        ]
    )
    colors: list[str] = field(default_factory=list)
    bar_width: float = 0.55
    y_range: tuple[float, float, float] | None = None
    animation: ChartAnimationProps = field(default_factory=ChartAnimationProps)


def _category_totals(series: list[dict[str, Any]], count: int) -> list[float]:
    totals = [0.0] * count
    for entry in series:
        values = entry.get("values", [])
        for index in range(count):
            totals[index] += float(values[index]) if index < len(values) else 0.0
    return totals


def _build_stacks(
    axes: Axes,
    series: list[dict[str, Any]],
    colors: list[str],
    *,
    bar_width: float,
) -> VGroup:
    count = max((len(entry.get("values", [])) for entry in series), default=0)
    stacks = VGroup()
    for cat_index in range(count):
        column = VGroup()
        y_base = 0.0
        for series_index, entry in enumerate(series):
            values = entry.get("values", [])
            value = float(values[cat_index]) if cat_index < len(values) else 0.0
            if value <= 0:
                continue
            x_center = cat_index + 0.5
            lower = axes.c2p(x_center - bar_width / 2, y_base)
            upper = axes.c2p(x_center + bar_width / 2, y_base + value)
            segment = Rectangle(
                width=max(abs(upper[0] - lower[0]), 0.001),
                height=max(abs(upper[1] - lower[1]), 0.001),
                fill_color=colors[series_index % len(colors)],
                fill_opacity=CHART_BAR_FILL_OPACITY,
                stroke_color="#0F172A",
                stroke_width=0.6,
            )
            segment.move_to([(upper[0] + lower[0]) / 2, (upper[1] + lower[1]) / 2, 0])
            column.add(segment)
            y_base += value
        stacks.add(column)
    return stacks


def _build_legend(series: list[dict[str, Any]], colors: list[str]) -> VGroup:
    rows = VGroup()
    for index, entry in enumerate(series):
        swatch = Rectangle(width=0.28, height=0.2, fill_color=colors[index % len(colors)], stroke_width=0)
        label = make_text(str(entry.get("name", f"Series {index + 1}")), font_size=22, color="#E2E8F0")
        rows.add(VGroup(swatch, label).arrange(RIGHT, buff=0.15))
    rows.arrange(DOWN, aligned_edge=LEFT, buff=0.15)
    return rows


def build_stacked_bar_chart(props: StackedBarChartProps | dict) -> StackedBarChartCard:
    from videoos_manim.props import merge_props

    resolved = merge_props(StackedBarChartProps, props, None)
    count = max((len(entry.get("values", [])) for entry in resolved.series), default=0)
    categories = resolved.categories[:count] if resolved.categories else [f"Cat {i + 1}" for i in range(count)]
    colors = pick_colors(len(resolved.series), resolved.colors or None)
    totals = _category_totals(resolved.series, count)
    y_range = resolved.y_range or auto_y_range(totals)

    title = build_chart_title(resolved.title) if resolved.title else None
    axes = build_chart_axes(x_range=(0, max(count, 1), 1), y_range=y_range)
    stacks = _build_stacks(axes, resolved.series, colors, bar_width=resolved.bar_width)
    labels = make_category_labels(axes, categories)
    legend = _build_legend(resolved.series, colors)

    chart_body = VGroup(axes, stacks, labels)
    body = VGroup(chart_body, legend).arrange(DOWN, buff=0.35)
    root = layout_chart(title, body)
    return StackedBarChartCard(root=root, title=title, axes=axes, stacks=stacks, labels=labels, legend=legend)


def play_stacked_bar_chart(
    scene: Scene,
    card: StackedBarChartCard,
    props: StackedBarChartProps | dict | None = None,
) -> None:
    from videoos_manim.props import merge_props

    resolved = merge_props(StackedBarChartProps, props, None)
    anim = resolved.animation
    add_background_to_scene(scene, resolved)
    flat_segments = VGroup(*[segment for column in card.stacks for segment in column])
    target_heights = [prepare_segment_rise(segment) for segment in flat_segments]
    scene.add(flat_segments)
    play_chart_intro(scene, title=card.title, axes=card.axes, labels=card.labels, anim=anim)
    play_bars_rise(scene, flat_segments, target_heights, run_time=anim.draw_run_time, lag_ratio=anim.lag_ratio)
    play_fade_labels(scene, card.legend, anim.title_run_time)


PREVIEW_PROPS = StackedBarChartProps(categories=["2021", "2022", "2023", "2024"])

PREVIEW_VARIANTS: dict[str, StackedBarChartProps] = {
    "default": PREVIEW_PROPS,
    "grid_bg": StackedBarChartProps(
        title="Cost Breakdown",
        background_style="grid",
        categories=["Q1", "Q2", "Q3", "Q4"],
        series=[
            {"name": "Labor", "values": [40, 42, 44, 46]},
            {"name": "Infra", "values": [22, 24, 23, 25]},
            {"name": "Other", "values": [10, 11, 12, 13]},
        ],
    ),
}


def _preview_props() -> StackedBarChartProps:
    import os

    variant = os.environ.get("VIDEOOS_PREVIEW_VARIANT", "default")
    return PREVIEW_VARIANTS.get(variant, PREVIEW_PROPS)


class PreviewScene(Scene):
    def construct(self) -> None:
        props = _preview_props()
        card = build_stacked_bar_chart(props)
        play_stacked_bar_chart(self, card, props)
        self.wait(props.animation.hold_seconds)
