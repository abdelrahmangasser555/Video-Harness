"""
Histogram — animated frequency distribution chart.

Props:
  - title, bins (list of labels), counts, colors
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
    pick_colors,
    play_bars_rise,
    play_chart_intro,
    prepare_bar_rise,
)
from components.verified.wrappers.background_wrapper import BackgroundWrapperProps, add_background_to_scene

COMPONENT_NAME = "histogram"
COMPONENT_CATEGORY = "statistics"


@dataclass
class HistogramCard:
    root: VGroup
    title: Text | None
    axes: Axes
    bars: VGroup
    labels: VGroup


@dataclass
class HistogramProps(BackgroundWrapperProps):
    title: str = "Response Time Distribution"
    bins: list[str] = field(default_factory=lambda: ["0-10", "10-20", "20-30", "30-40", "40+"])
    counts: list[float] = field(default_factory=lambda: [12.0, 28.0, 34.0, 18.0, 8.0])
    colors: list[str] = field(default_factory=list)
    y_range: tuple[float, float, float] | None = None
    bar_width: float = 0.72
    animation: ChartAnimationProps = field(default_factory=ChartAnimationProps)


def build_histogram(props: HistogramProps | dict) -> HistogramCard:
    from videoos_manim.props import merge_props

    resolved = merge_props(HistogramProps, props, None)
    count = len(resolved.counts)
    bins = resolved.bins[:count] if resolved.bins else [f"Bin {i + 1}" for i in range(count)]
    colors = pick_colors(count, resolved.colors or None)
    y_range = resolved.y_range or auto_y_range(resolved.counts)

    title = build_chart_title(resolved.title) if resolved.title else None
    axes = build_chart_axes(x_range=(0, max(count, 1), 1), y_range=y_range)
    bars = VGroup(
        *[
            make_bar_rect(axes, index, value, color, bar_width=resolved.bar_width)
            for index, (value, color) in enumerate(zip(resolved.counts, colors))
        ]
    )
    labels = make_category_labels(axes, bins, font_size=20)

    body = VGroup(axes, bars, labels)
    root = layout_chart(title, body)
    return HistogramCard(root=root, title=title, axes=axes, bars=bars, labels=labels)


def play_histogram(scene: Scene, card: HistogramCard, props: HistogramProps | dict | None = None) -> None:
    from videoos_manim.props import merge_props

    resolved = merge_props(HistogramProps, props, None)
    anim = resolved.animation
    add_background_to_scene(scene, resolved)
    target_heights = [prepare_bar_rise(bar, card.axes, index) for index, bar in enumerate(card.bars)]
    scene.add(card.bars)
    play_chart_intro(scene, title=card.title, axes=card.axes, labels=card.labels, anim=anim)
    play_bars_rise(scene, card.bars, target_heights, run_time=anim.draw_run_time, lag_ratio=anim.lag_ratio)


PREVIEW_PROPS = HistogramProps()

PREVIEW_VARIANTS: dict[str, HistogramProps] = {
    "default": PREVIEW_PROPS,
    "grid_bg": HistogramProps(
        title="Score Frequency",
        background_style="grid",
        bins=["50-59", "60-69", "70-79", "80-89", "90-100"],
        counts=[5, 11, 24, 31, 14],
    ),
}


def _preview_props() -> HistogramProps:
    import os

    variant = os.environ.get("VIDEOOS_PREVIEW_VARIANT", "default")
    return PREVIEW_VARIANTS.get(variant, PREVIEW_PROPS)


class PreviewScene(Scene):
    def construct(self) -> None:
        props = _preview_props()
        card = build_histogram(props)
        play_histogram(self, card, props)
        self.wait(props.animation.hold_seconds)
