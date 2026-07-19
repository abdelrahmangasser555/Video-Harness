"""
PieChart — animated pie or donut chart for composition / share statistics.

Props:
  - title, labels, values, colors, inner_radius (0 = pie, >0 = donut)
"""

from __future__ import annotations

from dataclasses import dataclass, field
import math

from manim import AnnularSector, DOWN, LEFT, ORIGIN, PI, Rectangle, RIGHT, Scene, Sector, Text, VGroup

from components.verified.utilities.chart_common import (
    CHART_BAR_FILL_OPACITY,
    ChartAnimationProps,
    build_chart_title,
    layout_chart,
    pick_colors,
    play_chart_intro,
    play_fade_labels,
    play_pie_reveal,
)
from components.verified.utilities.rtl_text import make_text
from components.verified.wrappers.background_wrapper import BackgroundWrapperProps, add_background_to_scene

COMPONENT_NAME = "pie_chart"
COMPONENT_CATEGORY = "statistics"

SLICE_GAP_RAD = 0.018


@dataclass
class PieChartCard:
    root: VGroup
    title: Text | None
    pie: VGroup
    sectors: VGroup
    legend: VGroup


@dataclass
class PieChartProps(BackgroundWrapperProps):
    title: str = "Traffic Sources"
    labels: list[str] = field(default_factory=lambda: ["Organic", "Paid", "Referral", "Direct"])
    values: list[float] = field(default_factory=lambda: [38.0, 27.0, 18.0, 17.0])
    colors: list[str] = field(default_factory=list)
    radius: float = 2.0
    inner_radius: float = 0.0
    show_legend: bool = True
    animation: ChartAnimationProps = field(default_factory=ChartAnimationProps)


def _build_sectors(
    values: list[float],
    colors: list[str],
    *,
    radius: float,
    inner_radius: float,
) -> VGroup:
    total = sum(values) or 1.0
    start_angle = PI / 2
    sectors = VGroup()
    gap = SLICE_GAP_RAD if len(values) > 1 else 0.0

    for value, color in zip(values, colors):
        angle = max((value / total) * 2 * math.pi - gap, 0.001)
        if inner_radius > 0:
            sector = AnnularSector(
                inner_radius=inner_radius,
                outer_radius=radius,
                angle=angle,
                start_angle=start_angle,
                fill_color=color,
                fill_opacity=CHART_BAR_FILL_OPACITY,
                stroke_width=0,
            )
        else:
            sector = Sector(
                radius=radius,
                angle=angle,
                start_angle=start_angle,
                fill_color=color,
                fill_opacity=CHART_BAR_FILL_OPACITY,
                stroke_width=0,
            )
        sectors.add(sector)
        start_angle -= (value / total) * 2 * math.pi

    sectors.move_to(ORIGIN)
    return sectors


def _build_legend(labels: list[str], colors: list[str], values: list[float]) -> VGroup:
    total = sum(values) or 1.0
    rows = VGroup()
    for label, color, value in zip(labels, colors, values):
        swatch = Rectangle(
            width=0.3,
            height=0.2,
            fill_color=color,
            fill_opacity=1.0,
            stroke_width=0,
        )
        pct = (value / total) * 100
        text = make_text(f"{label}  {pct:.0f}%", font_size=23, color="#E2E8F0")
        row = VGroup(swatch, text).arrange(RIGHT, buff=0.2)
        rows.add(row)
    rows.arrange(DOWN, aligned_edge=LEFT, buff=0.22)
    return rows


def build_pie_chart(props: PieChartProps | dict) -> PieChartCard:
    from videoos_manim.props import merge_props

    resolved = merge_props(PieChartProps, props, None)
    count = len(resolved.values)
    labels = resolved.labels[:count] if resolved.labels else [f"Slice {i + 1}" for i in range(count)]
    colors = pick_colors(count, resolved.colors or None)

    title = build_chart_title(resolved.title) if resolved.title else None
    sectors = _build_sectors(
        resolved.values,
        colors,
        radius=resolved.radius,
        inner_radius=resolved.inner_radius,
    )
    pie = VGroup(sectors)
    legend = _build_legend(labels, colors, resolved.values) if resolved.show_legend else VGroup()

    if len(legend) > 0:
        body = VGroup(VGroup(pie, legend).arrange(RIGHT, buff=1.0, aligned_edge=ORIGIN))
    else:
        body = VGroup(pie)

    root = layout_chart(title, body)
    return PieChartCard(root=root, title=title, pie=pie, sectors=sectors, legend=legend)


def play_pie_chart(scene: Scene, card: PieChartCard, props: PieChartProps | dict | None = None) -> None:
    from videoos_manim.props import merge_props

    resolved = merge_props(PieChartProps, props, None)
    anim = resolved.animation
    add_background_to_scene(scene, resolved)
    scene.add(card.sectors)
    play_chart_intro(scene, title=card.title, axes=None, labels=None, anim=anim)
    play_pie_reveal(scene, card.sectors, run_time=anim.draw_run_time, lag_ratio=anim.lag_ratio)
    play_fade_labels(scene, card.legend, anim.title_run_time)


PREVIEW_PROPS = PieChartProps()

PREVIEW_VARIANTS: dict[str, PieChartProps] = {
    "default": PREVIEW_PROPS,
    "donut": PieChartProps(
        title="Budget Allocation",
        inner_radius=1.05,
        radius=2.0,
        labels=["R&D", "Marketing", "Ops", "Reserve"],
        values=[35, 28, 22, 15],
    ),
}


def _preview_props() -> PieChartProps:
    import os

    variant = os.environ.get("VIDEOOS_PREVIEW_VARIANT", "default")
    return PREVIEW_VARIANTS.get(variant, PREVIEW_PROPS)


class PreviewScene(Scene):
    def construct(self) -> None:
        props = _preview_props()
        card = build_pie_chart(props)
        play_pie_chart(self, card, props)
        self.wait(props.animation.hold_seconds)
