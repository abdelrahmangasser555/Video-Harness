"""
ChartCommon — shared helpers for statistical chart components.

Animation principles (used by every statistics component):
  - Linear easing on all chart motion (no bounce / snap)
  - Bars: fixed width, height rises smoothly from the axis baseline
  - Lines: progressive Create draw left-to-right
  - Areas: fade fill in sync with the line draw
  - Pie: sequential slice fade-in (no GrowFromEdge explode)
  - Chrome (title, axes, labels): soft FadeIn
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from manim import (
    Axes,
    AnimationGroup,
    Create,
    DOWN,
    FadeIn,
    LaggedStart,
    Rectangle,
    Scene,
    Text,
    UP,
    VGroup,
    linear,
)

from components.verified.utilities.rtl_text import make_text

COMPONENT_NAME = "chart_common"
COMPONENT_CATEGORY = "utilities"

CHART_PALETTE: tuple[str, ...] = (
    "#38BDF8",
    "#22C55E",
    "#FBBF24",
    "#F472B6",
    "#A78BFA",
    "#FB7185",
    "#2DD4BF",
    "#F97316",
)

CHART_AXIS_COLOR = "#475569"
CHART_LABEL_COLOR = "#94A3B8"
CHART_TITLE_COLOR = "#F8FAFC"
CHART_BAR_STROKE = "#0F172A"
CHART_BAR_FILL_OPACITY = 0.92


@dataclass
class ChartAnimationProps:
    title_run_time: float = 0.55
    axes_run_time: float = 0.7
    draw_run_time: float = 1.6
    lag_ratio: float = 0.1
    hold_seconds: float = 0.9


def pick_colors(count: int, colors: list[str] | None = None) -> list[str]:
    palette = list(colors) if colors else list(CHART_PALETTE)
    if len(palette) >= count:
        return palette[:count]
    return [palette[index % len(palette)] for index in range(count)]


def build_chart_axes(
    *,
    x_range: tuple[float, float, float],
    y_range: tuple[float, float, float],
    x_length: float = 9.0,
    y_length: float = 4.6,
    axis_color: str = CHART_AXIS_COLOR,
    include_numbers: bool = True,
) -> Axes:
    axes = Axes(
        x_range=x_range,
        y_range=y_range,
        x_length=x_length,
        y_length=y_length,
        axis_config={"color": axis_color, "include_tip": False, "stroke_width": 1.8},
        tips=False,
    )
    if include_numbers:
        axes.add_coordinates()
    return axes


def build_chart_title(title: str, *, font_size: int = 36, color: str = CHART_TITLE_COLOR) -> Text:
    return make_text(title, font_size=font_size, color=color)


def layout_chart(title: Text | None, body: VGroup, *, title_buff: float = 0.34) -> VGroup:
    if title is None:
        return VGroup(body)
    title.to_edge(UP, buff=0.44)
    body.next_to(title, DOWN, buff=title_buff)
    return VGroup(title, body)


def make_category_labels(
    axes: Axes,
    categories: list[str],
    *,
    font_size: int = 21,
    color: str = CHART_LABEL_COLOR,
    buff: float = 0.24,
) -> VGroup:
    labels = VGroup()
    for index, category in enumerate(categories):
        label = make_text(category, font_size=font_size, color=color)
        label.next_to(axes.c2p(index + 0.5, 0), DOWN, buff=buff)
        labels.add(label)
    return labels


def make_bar_rect(
    axes: Axes,
    x_index: float,
    value: float,
    color: str,
    *,
    bar_width: float = 0.55,
    fill_opacity: float = CHART_BAR_FILL_OPACITY,
) -> Rectangle:
    x_center = x_index + 0.5
    upper = axes.c2p(x_center - bar_width / 2, value)
    lower = axes.c2p(x_center + bar_width / 2, 0)
    bar = Rectangle(
        width=max(abs(lower[0] - upper[0]), 0.001),
        height=max(abs(upper[1] - lower[1]), 0.001),
        fill_color=color,
        fill_opacity=fill_opacity,
        stroke_color=CHART_BAR_STROKE,
        stroke_width=0.8,
    )
    bar.move_to([(upper[0] + lower[0]) / 2, (upper[1] + lower[1]) / 2, 0])
    return bar


def prepare_bar_rise(bar: Rectangle, axes: Axes, x_index: float) -> float:
    """Collapse bar to baseline while preserving width. Returns target height."""
    target_height = bar.height
    floor_y = axes.c2p(x_index + 0.5, 0)[1]
    center_x = bar.get_center()[0]
    bar.stretch_to_fit_height(0.001, about_edge=DOWN)
    bar.move_to([center_x, floor_y, 0], aligned_edge=DOWN)
    return target_height


def prepare_segment_rise(segment: Rectangle) -> float:
    """Collapse a stacked segment from its bottom edge. Returns target height."""
    target_height = segment.height
    floor_y = segment.get_bottom()[1]
    center_x = segment.get_center()[0]
    segment.stretch_to_fit_height(0.001, about_edge=DOWN)
    segment.move_to([center_x, floor_y, 0], aligned_edge=DOWN)
    return target_height


def play_chart_intro(
    scene: Scene,
    *,
    title: Text | None,
    axes: Axes | None,
    labels: VGroup | None,
    anim: ChartAnimationProps,
) -> None:
    if title is not None:
        scene.play(FadeIn(title, shift=UP * 0.06), run_time=anim.title_run_time, rate_func=linear)
    if axes is not None:
        scene.play(FadeIn(axes), run_time=anim.axes_run_time, rate_func=linear)
    if labels is not None and len(labels) > 0:
        scene.play(FadeIn(labels), run_time=anim.axes_run_time * 0.55, rate_func=linear)


def play_bars_rise(
    scene: Scene,
    bars: VGroup,
    target_heights: list[float],
    *,
    run_time: float,
    lag_ratio: float,
) -> None:
    if len(bars) == 0:
        return
    animations = [
        bar.animate.stretch_to_fit_height(height, about_edge=DOWN).set_rate_func(linear)
        for bar, height in zip(bars, target_heights)
    ]
    scene.play(LaggedStart(*animations, lag_ratio=lag_ratio), run_time=run_time)


def play_line_draw(scene: Scene, line: Any, run_time: float) -> None:
    scene.play(Create(line, rate_func=linear), run_time=run_time)


def play_area_reveal(scene: Scene, area: Any, line: Any, *, run_time: float, target_opacity: float) -> None:
    area.set_fill(opacity=0)
    scene.play(
        AnimationGroup(
            Create(line, rate_func=linear),
            area.animate.set_fill(opacity=target_opacity).set_rate_func(linear),
            lag_ratio=0.25,
        ),
        run_time=run_time,
    )


def play_dots_reveal(scene: Scene, dots: VGroup, *, run_time: float, lag_ratio: float) -> None:
    if len(dots) == 0:
        return
    scene.play(
        LaggedStart(*[FadeIn(dot, scale=0.85) for dot in dots], lag_ratio=lag_ratio),
        run_time=run_time,
        rate_func=linear,
    )


def play_pie_reveal(scene: Scene, sectors: VGroup, *, run_time: float, lag_ratio: float) -> None:
    if len(sectors) == 0:
        return
    scene.play(
        LaggedStart(*[FadeIn(sector, scale=0.96) for sector in sectors], lag_ratio=lag_ratio),
        run_time=run_time,
        rate_func=linear,
    )


def play_fade_labels(scene: Scene, labels: VGroup, run_time: float) -> None:
    if len(labels) == 0:
        return
    scene.play(FadeIn(labels), run_time=run_time, rate_func=linear)


def auto_y_range(values: list[float], *, padding_ratio: float = 0.12) -> tuple[float, float, float]:
    if not values:
        return (0.0, 10.0, 2.0)
    low = min(0.0, min(values))
    high = max(values)
    if high == low:
        high = low + 1.0
    span = high - low
    padded_high = high + span * padding_ratio
    padded_low = low - span * padding_ratio if low < 0 else 0.0
    step = max(round((padded_high - padded_low) / 5, 1), 1.0)
    return (padded_low, padded_high, step)
