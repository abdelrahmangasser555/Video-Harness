"""
ComparisonList — benchmark table comparing models/options across rows.

Each row uses one value type for all data cells:
  - boolean — neutral cell, check / x / dash glyphs (no cell color fill)
  - rank — full cell color fill (high / med / low / none), labels customizable
  - number — numeric text with accent color
  - text — plain custom text in every cell

Animation order:
  1. Optional title + grid lines drawn
  2. Column headings fade in
  3. Benchmark labels fade in (``label_at_seconds`` per row)
  - timing_mode (str): sequential | absolute
    - sequential — ``at_seconds`` relative to after headings animate
    - absolute — ``at_seconds`` measured from video start (wall-clock)

Cell values can be plain strings or dicts:
  - ``{"value": "high", "label": "Excellent", "at_seconds": 3.0}``
  - Any unrecognized string in a boolean row renders as plain text

Background: mix in ``BackgroundWrapperProps`` fields (none | solid | grid | dotted).
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from manim import Group, Line, Mobject, Rectangle, Scene, Text, UP, VGroup, config

from components.verified.utilities.image_display import ImageDisplayProps, build_image
from components.verified.utilities.rtl_text import make_text
from components.verified.utilities.timed_reveal import TimedWriteEntry, play_timed_fades
from components.verified.wrappers.background_wrapper import BackgroundWrapperProps, add_background_to_scene

COMPONENT_NAME = "comparison_list"
COMPONENT_CATEGORY = "animations"

TimingMode = Literal["sequential", "absolute"]
ValueType = Literal["boolean", "rank", "number", "text", "image"]

RANK_COLORS = {
    "high": "#16A34A",
    "medium": "#CA8A04",
    "low": "#EA580C",
    "no": "#64748B",
    "none": "#64748B",
    "n/a": "#64748B",
    "na": "#64748B",
}

DEFAULT_RANK_LABELS = {
    "high": "High",
    "medium": "Med",
    "low": "Low",
    "no": "—",
    "none": "—",
    "n/a": "—",
    "na": "—",
}

RANK_FILL_OPACITY = 0.42
CELL_FILL = "#1E293B"
CELL_STROKE = "#334155"

YES_TOKENS = {"yes", "true", "1", "check", "y", "✓"}
NO_TOKENS = {"no", "false", "0", "x", "n", "✗"}
NA_TOKENS = {"na", "n/a", "none", "—", "-"}


@dataclass
class ParsedCellValue:
    raw: Any
    display: str
    image: str | None = None
    at_seconds: float | None = None


@dataclass
class ComparisonRowSpec:
    label: str
    value_type: ValueType
    values: list[ParsedCellValue]
    label_at_seconds: float = 0.0
    at_seconds: float = 0.0
    rank_labels: dict[str, str] = field(default_factory=dict)


@dataclass
class ComparisonCell:
    group: Group | VGroup
    background: Rectangle | None
    text: Text | None


@dataclass
class ComparisonRowVisual:
    spec: ComparisonRowSpec
    label_cell: ComparisonCell
    value_cells: list[ComparisonCell]
    label_group: VGroup
    values_group: VGroup


@dataclass
class ComparisonListCard:
    root: Group | VGroup
    title: Text | None
    header_row: VGroup
    rows: list[ComparisonRowVisual]
    grid_lines: VGroup


TimingMode = Literal["sequential", "absolute"]


@dataclass
class ComparisonListProps(BackgroundWrapperProps):
    title: str | None = "Comparison"
    column_headers: list[str] = field(default_factory=lambda: ["Models", "Gemini", "Opus", "Fable"])
    rows: list[dict[str, Any]] = field(default_factory=list)
    timing_mode: TimingMode = "sequential"
    fade_run_time: float = 0.7
    grid_draw_run_time: float = 1.0
    title_fade_run_time: float = 0.75
    header_fade_run_time: float = 0.65
    row_height: float = 0.92
    font_size: int = 28
    header_font_size: int = 32
    title_font_size: int = 40
    grid_color: str = "#475569"
    label_color: str = "#E2E8F0"
    number_color: str = "#38BDF8"
    table_width: float = 11.5
    top_buff: float = 0.65
    cell_image_max_width: float = 1.6
    cell_image_max_height: float = 0.72


def _parse_cell_value(raw: Any) -> ParsedCellValue:
    if isinstance(raw, dict):
        if raw.get("image"):
            return ParsedCellValue(
                raw=raw,
                display=str(raw.get("label", raw.get("text", ""))),
                image=str(raw["image"]),
                at_seconds=raw.get("at_seconds"),
            )
        value = raw.get("value", raw.get("text", ""))
        label = raw.get("label")
        display = str(label) if label is not None else str(value)
        at_seconds = raw.get("at_seconds")
        return ParsedCellValue(raw=value, display=display, at_seconds=at_seconds)
    return ParsedCellValue(raw=raw, display=str(raw))


def _parse_rows(raw_rows: list[dict[str, Any]]) -> list[ComparisonRowSpec]:
    parsed: list[ComparisonRowSpec] = []
    for raw in raw_rows:
        values = [_parse_cell_value(item) for item in raw.get("values", [])]
        rank_labels = dict(DEFAULT_RANK_LABELS)
        rank_labels.update(raw.get("rank_labels", {}))
        parsed.append(
            ComparisonRowSpec(
                label=str(raw.get("label", "")),
                value_type=raw.get("value_type", "number"),
                values=values,
                label_at_seconds=float(raw.get("label_at_seconds", 0.0)),
                at_seconds=float(raw.get("at_seconds", 0.0)),
                rank_labels=rank_labels,
            )
        )
    return parsed


def _format_boolean(value: Any, props: ComparisonListProps) -> tuple[str, str, str, float, bool]:
    normalized = str(value).strip().lower()
    if normalized in YES_TOKENS:
        return "✓", props.label_color, CELL_FILL, 0.12, False
    if normalized in NO_TOKENS:
        return "✗", props.label_color, CELL_FILL, 0.12, False
    if normalized in NA_TOKENS:
        return "—", "#94A3B8", CELL_FILL, 0.12, False
    return str(value), props.label_color, CELL_FILL, 0.12, False


def _format_rank(
    parsed: ParsedCellValue,
    rank_labels: dict[str, str],
) -> tuple[str, str, str, float, bool]:
    labels = {**DEFAULT_RANK_LABELS, **rank_labels}
    if isinstance(parsed.raw, dict) and parsed.raw.get("label") is not None:
        normalized = str(parsed.raw.get("value", parsed.display)).strip().lower()
        display = str(parsed.raw["label"])
    else:
        normalized = str(parsed.raw).strip().lower()
        display = labels.get(normalized, parsed.display)

    if normalized in {"high", "h"}:
        return display, "#F0FDF4", RANK_COLORS["high"], RANK_FILL_OPACITY, True
    if normalized in {"medium", "med", "m"}:
        return display, "#FEFCE8", RANK_COLORS["medium"], RANK_FILL_OPACITY, True
    if normalized in {"low", "l"}:
        return display, "#FFF7ED", RANK_COLORS["low"], RANK_FILL_OPACITY, True
    color = RANK_COLORS["no"]
    return display, "#F8FAFC", color, RANK_FILL_OPACITY, True


def _format_number(value: Any, accent: str) -> tuple[str, str, str, float, bool]:
    return str(value), accent, CELL_FILL, 0.18, False


def _format_text(display: str, props: ComparisonListProps) -> tuple[str, str, str, float, bool]:
    return display, props.label_color, CELL_FILL, 0.12, False


def _build_image_cell(
    *,
    image_path: str,
    width: float,
    height: float,
) -> ComparisonCell:
    cell_w = width - 0.06
    cell_h = height - 0.08
    bg = Rectangle(
        width=cell_w,
        height=cell_h,
        fill_color=CELL_FILL,
        fill_opacity=0.12,
        stroke_color=CELL_STROKE,
        stroke_width=0.8,
        stroke_opacity=0.55,
    )
    image = build_image(
        ImageDisplayProps(
            path=image_path,
            max_width=cell_w * 0.88,
            max_height=cell_h * 0.82,
        )
    )
    image.move_to(bg.get_center())
    group = Group(bg, image)
    return ComparisonCell(group=group, background=bg, text=None)


def _build_cell(
    *,
    glyph: str,
    text_color: str,
    fill_color: str,
    width: float,
    height: float,
    font_size: int,
    fill_opacity: float,
    is_rank: bool,
) -> ComparisonCell:
    cell_w = width if is_rank else width - 0.06
    cell_h = height if is_rank else height - 0.08
    bg = Rectangle(
        width=cell_w,
        height=cell_h,
        fill_color=fill_color,
        fill_opacity=fill_opacity,
        stroke_color=CELL_STROKE,
        stroke_width=0 if is_rank else 0.8,
        stroke_opacity=0.0 if is_rank else 0.55,
    )
    text = make_text(glyph, font_size=font_size, color=text_color)
    text.move_to(bg.get_center())
    group = VGroup(bg, text)
    return ComparisonCell(group=group, background=bg, text=text)


def _value_cell(
    parsed: ParsedCellValue,
    value_type: ValueType,
    props: ComparisonListProps,
    rank_labels: dict[str, str],
    cell_w: float,
    cell_h: float,
) -> ComparisonCell:
    if value_type == "image" or parsed.image:
        image_path = parsed.image or str(parsed.raw)
        return _build_image_cell(image_path=image_path, width=cell_w, height=cell_h)
    if value_type == "text":
        glyph, text_color, fill, opacity, is_rank = _format_text(parsed.display, props)
    elif value_type == "boolean":
        glyph, text_color, fill, opacity, is_rank = _format_boolean(parsed.raw, props)
    elif value_type == "rank":
        glyph, text_color, fill, opacity, is_rank = _format_rank(parsed, rank_labels)
    else:
        glyph, text_color, fill, opacity, is_rank = _format_number(parsed.raw, props.number_color)

    return _build_cell(
        glyph=glyph,
        text_color=text_color,
        fill_color=fill,
        width=cell_w,
        height=cell_h,
        font_size=props.font_size + (2 if value_type == "boolean" else 0),
        fill_opacity=opacity,
        is_rank=is_rank,
    )


def _label_cell(label: str, props: ComparisonListProps, cell_w: float, cell_h: float) -> ComparisonCell:
    return _build_cell(
        glyph=label,
        text_color=props.label_color,
        fill_color=CELL_FILL,
        width=cell_w,
        height=cell_h,
        font_size=props.font_size,
        fill_opacity=0.12,
        is_rank=False,
    )


def _build_grid_lines(
    *,
    left: float,
    right: float,
    top: float,
    bottom: float,
    col_xs: list[float],
    row_ys: list[float],
    grid_color: str,
) -> VGroup:
    lines = VGroup()
    for x in col_xs:
        lines.add(Line([x, top, 0], [x, bottom, 0], color=grid_color, stroke_width=1.6))
    for y in row_ys:
        lines.add(Line([left, y, 0], [right, y, 0], color=grid_color, stroke_width=1.6))
    return lines


def build_comparison_list(props: ComparisonListProps | dict) -> ComparisonListCard:
    from videoos_manim.props import merge_props

    resolved = merge_props(ComparisonListProps, props, None)
    if not resolved.rows:
        resolved = merge_props(
            ComparisonListProps,
            resolved,
            {
                "rows": [
                    {
                        "label": "Reasoning",
                        "value_type": "number",
                        "values": ["5.5", "x", "4.2"],
                        "label_at_seconds": 0.6,
                        "at_seconds": 2.0,
                    },
                    {
                        "label": "Speed",
                        "value_type": "rank",
                        "values": ["high", "medium", "low"],
                        "label_at_seconds": 1.2,
                        "at_seconds": 2.8,
                    },
                    {
                        "label": "Multimodal",
                        "value_type": "boolean",
                        "values": ["yes", "yes", "no"],
                        "label_at_seconds": 1.8,
                        "at_seconds": 3.6,
                    },
                ],
            },
        )

    headers = resolved.column_headers
    col_count = len(headers)
    table_w = resolved.table_width
    table_left = -table_w / 2
    col_width = table_w / col_count
    row_h = resolved.row_height

    col_centers = [table_left + col_width * (index + 0.5) for index in range(col_count)]
    col_boundaries = [table_left + col_width * index for index in range(col_count + 1)]

    header_cells: list[ComparisonCell] = []
    for index, header in enumerate(headers):
        cell = _build_cell(
            glyph=header,
            text_color=resolved.label_color,
            fill_color="#0F172A",
            width=col_width,
            height=row_h,
            font_size=resolved.header_font_size,
            fill_opacity=0.35,
            is_rank=False,
        )
        cell.group.move_to([col_centers[index], 0, 0])
        header_cells.append(cell)
    header_row = VGroup(*[cell.group for cell in header_cells])

    title_mob: Text | None = None
    if resolved.title:
        title_mob = make_text(resolved.title, font_size=resolved.title_font_size, color=resolved.label_color)
        title_mob.to_edge(UP, buff=resolved.top_buff)

    table_top_y = (title_mob.get_bottom()[1] - 0.35) if title_mob else config.frame_height / 2 - 0.8
    header_row.move_to([0, table_top_y - row_h / 2, 0])

    row_visuals: list[ComparisonRowVisual] = []
    parsed_rows = _parse_rows(resolved.rows)

    for row_index, row_spec in enumerate(parsed_rows):
        row_y = header_row.get_bottom()[1] - row_h / 2 - row_index * row_h
        label = _label_cell(row_spec.label, resolved, col_width, row_h)
        label.group.move_to([col_centers[0], row_y, 0])

        value_cells: list[ComparisonCell] = []
        for col_index, parsed in enumerate(row_spec.values[: col_count - 1]):
            cell = _value_cell(parsed, row_spec.value_type, resolved, row_spec.rank_labels, col_width, row_h)
            cell.group.move_to([col_centers[col_index + 1], row_y, 0])
            value_cells.append(cell)

        while len(value_cells) < col_count - 1:
            empty = ParsedCellValue(raw="—", display="—")
            cell = _value_cell(empty, row_spec.value_type, resolved, row_spec.rank_labels, col_width, row_h)
            cell.group.move_to([col_centers[len(value_cells) + 1], row_y, 0])
            value_cells.append(cell)

        label_group = VGroup(label.group)
        if any(cell.text is None for cell in value_cells):
            values_group: Group | VGroup = Group(*[cell.group for cell in value_cells])
        else:
            values_group = VGroup(*[cell.group for cell in value_cells])
        row_visuals.append(
            ComparisonRowVisual(
                spec=row_spec,
                label_cell=label,
                value_cells=value_cells,
                label_group=label_group,
                values_group=values_group,
            )
        )

    table_bottom_y = row_visuals[-1].label_group.get_bottom()[1] if row_visuals else header_row.get_bottom()[1]
    table_top_line_y = header_row.get_top()[1] + row_h * 0.04
    table_bottom_line_y = table_bottom_y - row_h * 0.04

    row_boundaries = [header_row.get_bottom()[1]]
    for visual in row_visuals:
        row_boundaries.append(visual.label_group.get_bottom()[1])

    grid_lines = _build_grid_lines(
        left=table_left,
        right=table_left + table_w,
        top=table_top_line_y,
        bottom=table_bottom_line_y,
        col_xs=col_boundaries,
        row_ys=[table_top_line_y, *row_boundaries, table_bottom_line_y],
        grid_color=resolved.grid_color,
    )

    parts: list[Any] = [grid_lines, header_row]
    if title_mob is not None:
        parts.insert(0, title_mob)
    for visual in row_visuals:
        parts.append(visual.label_group)
        parts.append(visual.values_group)

    has_image_cells = any(
        cell.text is None for visual in row_visuals for cell in visual.value_cells
    )
    if has_image_cells:
        root = Group(*parts)
    else:
        root = VGroup(*parts)

    return ComparisonListCard(
        root=root,
        title=title_mob,
        header_row=header_row,
        rows=row_visuals,
        grid_lines=grid_lines,
    )


def play_comparison_list(
    scene: Scene,
    card: ComparisonListCard,
    props: ComparisonListProps | dict | None = None,
) -> None:
    from manim import Create, FadeIn

    from videoos_manim.props import merge_props

    resolved = merge_props(ComparisonListProps, props, None)
    add_background_to_scene(scene, resolved)

    if card.title is not None:
        scene.play(FadeIn(card.title, shift=UP * 0.12), run_time=resolved.title_fade_run_time)

    scene.play(Create(card.grid_lines), run_time=resolved.grid_draw_run_time)
    scene.play(FadeIn(card.header_row, shift=UP * 0.06), run_time=resolved.header_fade_run_time)

    label_entries: list[TimedWriteEntry] = []
    value_entries: list[TimedWriteEntry] = []
    for visual in card.rows:
        label_entries.append(
            TimedWriteEntry(
                mobject=visual.label_group,
                at_seconds=visual.spec.label_at_seconds,
                run_time=resolved.fade_run_time,
            )
        )

        has_cell_timing = any(
            index < len(visual.spec.values) and visual.spec.values[index].at_seconds is not None
            for index in range(len(visual.value_cells))
        )
        if has_cell_timing:
            for index, cell in enumerate(visual.value_cells):
                parsed = visual.spec.values[index] if index < len(visual.spec.values) else None
                at = parsed.at_seconds if parsed is not None and parsed.at_seconds is not None else visual.spec.at_seconds
                value_entries.append(
                    TimedWriteEntry(
                        mobject=cell.group,
                        at_seconds=at,
                        run_time=resolved.fade_run_time,
                    )
                )
        else:
            value_entries.append(
                TimedWriteEntry(
                    mobject=visual.values_group,
                    at_seconds=visual.spec.at_seconds,
                    run_time=resolved.fade_run_time,
                )
            )

    play_timed_fades(
        scene,
        label_entries + value_entries,
        from_scene_start=resolved.timing_mode == "absolute",
    )


_BASE_ROWS = [
    {
        "label": "Reasoning",
        "value_type": "number",
        "values": ["5.5", "x", "4.2"],
        "label_at_seconds": 0.5,
        "at_seconds": 2.0,
    },
    {
        "label": "Speed",
        "value_type": "rank",
        "values": ["high", "medium", "low"],
        "label_at_seconds": 1.0,
        "at_seconds": 2.8,
    },
    {
        "label": "Multimodal",
        "value_type": "boolean",
        "values": ["yes", "yes", "no"],
        "label_at_seconds": 1.5,
        "at_seconds": 3.6,
    },
]

PREVIEW_PROPS = ComparisonListProps(
    title="Comparison list",
    column_headers=["Models", "Gemini", "Opus", "Fable"],
    rows=_BASE_ROWS,
)

PREVIEW_VARIANTS: dict[str, ComparisonListProps] = {
    "default": PREVIEW_PROPS,
    "grid_bg": ComparisonListProps(
        title="Comparison list",
        background_style="grid",
        background_color="#0B1220",
        grid_color="#1E293B",
        column_headers=["Models", "Gemini", "Opus", "Fable"],
        rows=_BASE_ROWS,
    ),
    "dotted_bg": ComparisonListProps(
        title="Comparison list",
        background_style="dotted",
        background_color="#0F172A",
        dot_color="#334155",
        column_headers=["Models", "Gemini", "Opus", "Fable"],
        rows=_BASE_ROWS,
    ),
    "staggered_cells": ComparisonListProps(
        title="Staggered cells (scene time)",
        timing_mode="absolute",
        column_headers=["Models", "Gemini", "Opus", "Fable"],
        rows=[
            {
                "label": "Reasoning",
                "value_type": "number",
                "values": [
                    {"value": "5.5", "at_seconds": 5.0},
                    {"value": "x", "at_seconds": 6.0},
                    {"value": "4.2", "at_seconds": 7.0},
                ],
                "label_at_seconds": 3.5,
            },
            {
                "label": "Speed",
                "value_type": "rank",
                "values": [
                    {"value": "high", "at_seconds": 8.0},
                    {"value": "medium", "at_seconds": 9.0},
                    {"value": "low", "at_seconds": 10.0},
                ],
                "label_at_seconds": 4.0,
            },
            {
                "label": "Multimodal",
                "value_type": "boolean",
                "values": [
                    {"value": "yes", "at_seconds": 11.0},
                    {"value": "yes", "at_seconds": 12.0},
                    {"value": "no", "at_seconds": 13.0},
                ],
                "label_at_seconds": 4.5,
            },
        ],
    ),
    "custom_labels": ComparisonListProps(
        title="Custom rank labels",
        column_headers=["Models", "Gemini", "Opus", "Fable"],
        rows=[
            {
                "label": "Reasoning",
                "value_type": "text",
                "values": ["Best-in-class", "Good", "Fair"],
                "label_at_seconds": 0.5,
                "at_seconds": 2.2,
            },
            {
                "label": "Speed",
                "value_type": "rank",
                "rank_labels": {"high": "Blazing", "medium": "Steady", "low": "Slow"},
                "values": [
                    {"value": "high", "label": "Blazing"},
                    {"value": "medium", "label": "Steady"},
                    {"value": "low", "label": "Slow"},
                ],
                "label_at_seconds": 1.0,
                "at_seconds": 3.0,
            },
            {
                "label": "Notes",
                "value_type": "text",
                "values": ["Ship it", "Maybe", "Wait"],
                "label_at_seconds": 1.5,
                "at_seconds": 3.8,
            },
        ],
    ),
    "fast_benchmarks": ComparisonListProps(
        title="Fast benchmark reveal",
        column_headers=["Models", "Gemini", "Opus", "Fable"],
        fade_run_time=0.45,
        rows=[
            {**row, "label_at_seconds": 0.2 + i * 0.25, "at_seconds": 1.2 + i * 0.5}
            for i, row in enumerate(_BASE_ROWS)
        ],
    ),
    "arabic": ComparisonListProps(
        title="مقارنة النماذج",
        column_headers=["النماذج", "جيميني", "أوبوس", "فابل"],
        rows=[
            {
                "label": "الاستدلال",
                "value_type": "number",
                "values": ["5.5", "x", "4.2"],
                "label_at_seconds": 0.5,
                "at_seconds": 2.0,
            },
            {
                "label": "السرعة",
                "value_type": "rank",
                "values": ["high", "medium", "low"],
                "label_at_seconds": 1.0,
                "at_seconds": 2.8,
            },
            {
                "label": "متعدد الوسائط",
                "value_type": "boolean",
                "values": ["yes", "yes", "no"],
                "label_at_seconds": 1.5,
                "at_seconds": 3.6,
            },
        ],
    ),
    "with_images": ComparisonListProps(
        title="Visual comparison",
        column_headers=["Models", "Gemini", "Opus", "Fable"],
        rows=[
            {
                "label": "Preview",
                "value_type": "image",
                "values": [
                    {"image": "projects/project_test_001/raw/img1.jpeg"},
                    {"image": "projects/project_test_001/raw/img2.jpeg"},
                    {"image": "projects/project_test_001/raw/img3.jpeg"},
                ],
                "label_at_seconds": 0.5,
                "at_seconds": 2.0,
            },
            {
                "label": "Speed",
                "value_type": "rank",
                "values": ["high", "medium", "low"],
                "label_at_seconds": 1.0,
                "at_seconds": 2.8,
            },
        ],
    ),
}


def _preview_props() -> ComparisonListProps:
    import os

    variant = os.environ.get("VIDEOOS_PREVIEW_VARIANT", "default")
    return PREVIEW_VARIANTS.get(variant, PREVIEW_PROPS)


def _preview_hold_seconds(props: ComparisonListProps) -> float:
    peak = 2.0
    for row in props.rows:
        peak = max(peak, float(row.get("label_at_seconds", 0)), float(row.get("at_seconds", 0)))
        for value in row.get("values", []):
            if isinstance(value, dict) and value.get("at_seconds") is not None:
                peak = max(peak, float(value["at_seconds"]))
    return peak + props.fade_run_time + 1.0


class PreviewScene(Scene):
    def construct(self) -> None:
        props = _preview_props()
        card = build_comparison_list(props)
        play_comparison_list(self, card, props)
        self.wait(_preview_hold_seconds(props))
