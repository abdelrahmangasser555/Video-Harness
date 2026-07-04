"""
DualColumnLists — two side-by-side lists (advantages/disadvantages or any paired topics).

Left column defaults to green, right to red. Pale tinted panel backgrounds with saturated
headers and text for contrast. Items animate in with Manim ``Write``.

Animation order (when title is set):
  1. Title Write
  2. Divider + cross header rules drawn with Create
  3. Column headers Write
  4. List items (sequential or absolute timing)

Customizable props:
  - layout_mode (str): panel | fullscreen_split
  - title (str | None): optional heading above both columns
  - left_title / right_title (str): column headers
  - left_color / right_color (str): accent colors for headers and text
  - panel_opacity (float): background tint strength (0–1)
  - divider_opacity (float): center vertical line opacity
  - left_items / right_items (list[dict]): ``text`` and/or ``image`` path per item
  - timing_mode (str): sequential | absolute
    - sequential — even gaps between items
    - absolute — each item ``at_seconds`` from video start (wall-clock)
  - sequential_gap (float): pause between items in sequential mode
  - write_run_time (float): Write duration per line
  - line_draw_run_time (float): Create duration for divider/rules
  - font_size (int): list item font size
  - header_font_size (int): column header font size
  - title_font_size (int): optional title size
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from manim import DOWN, LEFT, Line, Mobject, RIGHT, Rectangle, Scene, Text, UP, VGroup, Write, config
from manim import Group

from components.verified.utilities.image_display import build_image_item
from components.verified.utilities.rtl_text import make_list_line, make_text
from components.verified.utilities.timed_reveal import TimedWriteEntry, play_sequential_reveals, play_timed_reveals
from components.verified.wrappers.background_wrapper import BackgroundWrapperProps, add_background_to_scene

COMPONENT_NAME = "dual_column_lists"
COMPONENT_CATEGORY = "animations"

TimingMode = Literal["sequential", "absolute"]
LayoutMode = Literal["panel", "fullscreen_split"]


@dataclass
class DualColumnItem:
    text: str
    image: str | None = None
    column: Literal["left", "right"] = "left"
    at_seconds: float | None = None
    order: int | None = None


@dataclass
class DualColumnPanel:
    """One column panel — background, header, and text lines."""

    root: Group | VGroup
    background: Rectangle
    header: Text
    items: Group | VGroup
    item_mobjects: list[Mobject]


@dataclass
class DualColumnListsCard:
    root: Group | VGroup
    title: Text | None
    divider: Line
    left_rule: Line
    right_rule: Line
    left: DualColumnPanel
    right: DualColumnPanel


@dataclass
class DualColumnListsProps(BackgroundWrapperProps):
    title: str | None = None
    layout_mode: LayoutMode = "panel"
    left_title: str = "Advantages"
    right_title: str = "Disadvantages"
    left_color: str = "#22C55E"
    right_color: str = "#EF4444"
    left_text_color: str | None = None
    right_text_color: str | None = None
    panel_opacity: float = 0.14
    fullscreen_fill_opacity: float = 0.44
    panel_fill: str = "#0F172A"
    item_image_max_width: float = 1.75
    item_image_max_height: float = 1.0
    divider_opacity: float = 0.32
    divider_color: str = "#94A3B8"
    timing_mode: TimingMode = "sequential"
    sequential_gap: float = 0.45
    write_run_time: float = 0.6
    line_draw_run_time: float = 0.85
    font_size: int = 32
    header_font_size: int = 40
    title_font_size: int = 46
    top_buff: float = 0.55
    title_buff: float = 0.42
    left_items: list[dict[str, Any]] = field(default_factory=list)
    right_items: list[dict[str, Any]] = field(default_factory=list)


def _parse_items(raw_items: list[dict[str, Any]], column: Literal["left", "right"]) -> list[DualColumnItem]:
    parsed: list[DualColumnItem] = []
    for index, raw in enumerate(raw_items):
        parsed.append(
            DualColumnItem(
                text=str(raw.get("text", "")),
                image=raw.get("image"),
                column=column,
                at_seconds=raw.get("at_seconds"),
                order=raw.get("order", index),
            )
        )
    return parsed


def _text_color(props: DualColumnListsProps, side: Literal["left", "right"], accent: str) -> str:
    if side == "left" and props.left_text_color is not None:
        return props.left_text_color
    if side == "right" and props.right_text_color is not None:
        return props.right_text_color
    if props.layout_mode == "fullscreen_split":
        return "#F8FAFC"
    return accent


def _build_item_mobject(item: DualColumnItem, props: DualColumnListsProps, text_color: str) -> Mobject:
    raw = {"text": item.text, "image": item.image}
    if item.image:
        return build_image_item(
            raw,
            font_size=props.font_size,
            color=text_color,
            max_width=props.item_image_max_width,
            max_height=props.item_image_max_height,
        )
    return make_list_line(
        item.text,
        marker="•",
        style="bullet",
        font_size=props.font_size,
        color=text_color,
    )


def _build_panel(
    *,
    title: str,
    accent: str,
    side: Literal["left", "right"],
    items: list[DualColumnItem],
    props: DualColumnListsProps,
    content_top_y: float,
) -> DualColumnPanel:
    frame_w = config.frame_width
    frame_h = config.frame_height
    text_color = _text_color(props, side, accent)

    if props.layout_mode == "fullscreen_split":
        panel_w = frame_w / 2
        panel_h = frame_h
        fill_opacity = props.fullscreen_fill_opacity
    else:
        panel_w = frame_w / 2 - 0.28
        panel_h = frame_h - content_top_y - 0.45
        fill_opacity = props.panel_opacity

    background = Rectangle(
        width=panel_w,
        height=panel_h,
        fill_color=accent,
        fill_opacity=fill_opacity,
        stroke_width=0,
    )

    header = make_text(title, font_size=props.header_font_size, color=text_color)

    item_mobjects: list[Mobject] = []
    for item in items:
        item_mobjects.append(_build_item_mobject(item, props, text_color))

    if item_mobjects:
        if any(not isinstance(mob, (Text, VGroup)) for mob in item_mobjects):
            items_group: Group | VGroup = Group(*item_mobjects)
        else:
            items_group = VGroup(*item_mobjects).arrange(DOWN, buff=0.3)
    else:
        items_group = VGroup()

    if props.layout_mode == "fullscreen_split":
        half_center_x = -frame_w / 4 if side == "left" else frame_w / 4
        background.move_to([half_center_x, 0, 0])
        header_y = content_top_y - 0.38
        header.move_to([half_center_x, header_y, 0])
    else:
        panel_top = content_top_y
        background.move_to([0, panel_top - panel_h / 2, 0])
        if side == "left":
            background.to_edge(LEFT, buff=0.18)
        else:
            background.to_edge(RIGHT, buff=0.18)
        header_y = panel_top - 0.38
        header.move_to([background.get_center()[0], header_y, 0])

    if item_mobjects:
        if isinstance(items_group, Group):
            cursor_y = header.get_bottom()[1] - 0.38
            for mob in item_mobjects:
                mob.move_to([header.get_center()[0], cursor_y - mob.height / 2, 0])
                cursor_y -= mob.height + 0.3
        else:
            items_group.next_to(header, DOWN, buff=0.38)
            items_group.set_x(header.get_center()[0])

    if isinstance(items_group, Group):
        content: Group | VGroup = Group(header, items_group)
        panel_root: Group | VGroup = Group(background, content)
    else:
        content = VGroup(header, items_group)
        panel_root = VGroup(background, content)

    return DualColumnPanel(
        root=panel_root,
        background=background,
        header=header,
        items=items_group,
        item_mobjects=item_mobjects,
    )


def build_dual_column_lists(props: DualColumnListsProps | dict) -> DualColumnListsCard:
    from videoos_manim.props import merge_props

    resolved = merge_props(DualColumnListsProps, props, None)
    if not resolved.left_items and not resolved.right_items:
        resolved = merge_props(
            DualColumnListsProps,
            resolved,
            {
                "left_items": [
                    {"text": "Faster iteration"},
                    {"text": "Lower cost"},
                    {"text": "Easy to customize"},
                ],
                "right_items": [
                    {"text": "Needs more setup"},
                    {"text": "Learning curve"},
                ],
            },
        )

    left_parsed = _parse_items(resolved.left_items, "left")
    right_parsed = _parse_items(resolved.right_items, "right")

    title_mob: Text | None = None
    content_top_y = config.frame_height / 2 - resolved.top_buff
    if resolved.title:
        title_mob = make_text(resolved.title, font_size=resolved.title_font_size, color="#F1F5F9")
        title_mob.to_edge(UP, buff=resolved.top_buff)
        content_top_y = title_mob.get_bottom()[1] - resolved.title_buff

    left_panel = _build_panel(
        title=resolved.left_title,
        accent=resolved.left_color,
        side="left",
        items=left_parsed,
        props=resolved,
        content_top_y=content_top_y,
    )
    right_panel = _build_panel(
        title=resolved.right_title,
        accent=resolved.right_color,
        side="right",
        items=right_parsed,
        props=resolved,
        content_top_y=content_top_y,
    )

    rule_y = left_panel.header.get_bottom()[1] - 0.18

    if resolved.layout_mode == "fullscreen_split":
        frame_h = config.frame_height
        divider_top = frame_h / 2 - 0.05
        divider_bottom = -frame_h / 2 + 0.05
        left_rule_start = -config.frame_width / 2
        right_rule_end = config.frame_width / 2
    else:
        divider_top = max(left_panel.background.get_top()[1], right_panel.background.get_top()[1]) + 0.05
        divider_bottom = min(left_panel.background.get_bottom()[1], right_panel.background.get_bottom()[1]) - 0.05
        left_rule_start = left_panel.background.get_left()[0] + 0.12
        right_rule_end = right_panel.background.get_right()[0] - 0.12

    divider = Line(
        [0, divider_top, 0],
        [0, divider_bottom, 0],
        color=resolved.divider_color,
        stroke_width=2.2,
        stroke_opacity=resolved.divider_opacity,
    )

    left_rule = Line(
        [left_rule_start, rule_y, 0],
        [0, rule_y, 0],
        color=_text_color(resolved, "left", resolved.left_color),
        stroke_width=3,
    )
    right_rule = Line(
        [0, rule_y, 0],
        [right_rule_end, rule_y, 0],
        color=_text_color(resolved, "right", resolved.right_color),
        stroke_width=3,
    )

    parts = [left_panel.root, right_panel.root, divider, left_rule, right_rule]
    if title_mob is not None:
        parts.insert(0, title_mob)
    has_image_items = any(
        item.image for item in left_parsed + right_parsed
    )
    if has_image_items:
        root = Group(*parts)
    else:
        root = VGroup(*parts)

    card = DualColumnListsCard(
        root=root,
        title=title_mob,
        divider=divider,
        left_rule=left_rule,
        right_rule=right_rule,
        left=left_panel,
        right=right_panel,
    )
    card._parsed_left = left_parsed  # type: ignore[attr-defined]
    card._parsed_right = right_parsed  # type: ignore[attr-defined]
    card._props = resolved  # type: ignore[attr-defined]
    return card


def _ordered_items(card: DualColumnListsCard) -> list[tuple[DualColumnItem, Mobject]]:
    left_items: list[DualColumnItem] = card._parsed_left  # type: ignore[attr-defined]
    right_items: list[DualColumnItem] = card._parsed_right  # type: ignore[attr-defined]
    pairs: list[tuple[DualColumnItem, Text]] = []
    for item, mob in zip(left_items, card.left.item_mobjects, strict=False):
        pairs.append((item, mob))
    for item, mob in zip(right_items, card.right.item_mobjects, strict=False):
        pairs.append((item, mob))
    pairs.sort(key=lambda pair: pair[0].order if pair[0].order is not None else 0)
    return pairs


def play_dual_column_lists(
    scene: Scene,
    card: DualColumnListsCard,
    props: DualColumnListsProps | dict | None = None,
) -> None:
    """Animate title → drawn lines → headers → list items."""
    from manim import Create, FadeIn

    from videoos_manim.props import merge_props

    resolved = merge_props(DualColumnListsProps, props, None)

    add_background_to_scene(scene, resolved)

    if resolved.layout_mode == "fullscreen_split":
        scene.play(
            FadeIn(card.left.background),
            FadeIn(card.right.background),
            run_time=resolved.line_draw_run_time * 0.6,
        )
    else:
        scene.add(card.left.background, card.right.background)

    if card.title is not None:
        scene.play(Write(card.title), run_time=resolved.write_run_time)

    scene.play(
        Create(card.divider),
        Create(card.left_rule),
        Create(card.right_rule),
        run_time=resolved.line_draw_run_time,
    )

    scene.play(
        Write(card.left.header),
        Write(card.right.header),
        run_time=resolved.write_run_time,
    )

    pairs = _ordered_items(card)

    if resolved.timing_mode == "absolute":
        entries: list[TimedWriteEntry] = []
        for index, (item, mob) in enumerate(pairs):
            at = item.at_seconds if item.at_seconds is not None else index * (resolved.write_run_time + resolved.sequential_gap)
            entries.append(
                TimedWriteEntry(
                    mobject=mob,
                    at_seconds=at,
                    run_time=resolved.write_run_time,
                )
            )
        play_timed_reveals(scene, entries, from_scene_start=True)
    else:
        play_sequential_reveals(
            scene,
            [mob for _, mob in pairs],
            reveal_run_time=resolved.write_run_time,
            gap=resolved.sequential_gap,
        )


PREVIEW_PROPS = DualColumnListsProps(
    title="Build vs Buy",
    left_title="Advantages",
    right_title="Disadvantages",
    timing_mode="sequential",
    left_items=[
        {"text": "Fast to ship"},
        {"text": "Easy to reuse"},
    ],
    right_items=[
        {"text": "Needs polish"},
        {"text": "More moving parts"},
    ],
)

PREVIEW_VARIANTS: dict[str, DualColumnListsProps] = {
    "default": PREVIEW_PROPS,
    "grid_bg": DualColumnListsProps(
        title="Build vs Buy",
        background_style="grid",
        background_color="#0B1220",
        grid_color="#1E293B",
        left_title="Advantages",
        right_title="Disadvantages",
        left_items=PREVIEW_PROPS.left_items,
        right_items=PREVIEW_PROPS.right_items,
    ),
    "dotted_bg": DualColumnListsProps(
        title="Build vs Buy",
        background_style="dotted",
        background_color="#0F172A",
        dot_color="#334155",
        left_title="Advantages",
        right_title="Disadvantages",
        left_items=PREVIEW_PROPS.left_items,
        right_items=PREVIEW_PROPS.right_items,
    ),
    "absolute_timing": DualColumnListsProps(
        title="Build vs Buy",
        timing_mode="absolute",
        left_title="Advantages",
        right_title="Disadvantages",
        left_items=[
            {"text": "Fast to ship", "at_seconds": 5.0, "order": 0},
            {"text": "Easy to reuse", "at_seconds": 10.0, "order": 2},
        ],
        right_items=[
            {"text": "Needs polish", "at_seconds": 7.0, "order": 1},
            {"text": "More moving parts", "at_seconds": 12.0, "order": 3},
        ],
    ),
    "no_title": DualColumnListsProps(
        title=None,
        left_title="Pros",
        right_title="Cons",
        left_items=PREVIEW_PROPS.left_items,
        right_items=PREVIEW_PROPS.right_items,
    ),
    "fullscreen_split": DualColumnListsProps(
        title="Build vs Buy",
        layout_mode="fullscreen_split",
        left_title="Advantages",
        right_title="Disadvantages",
        background_style="none",
        left_items=PREVIEW_PROPS.left_items,
        right_items=PREVIEW_PROPS.right_items,
    ),
    "arabic": DualColumnListsProps(
        title="البناء مقابل الشراء",
        left_title="المزايا",
        right_title="العيوب",
        left_items=[
            {"text": "إطلاق أسرع"},
            {"text": "سهل إعادة الاستخدام"},
        ],
        right_items=[
            {"text": "يحتاج تحسين"},
            {"text": "أجزاء أكثر"},
        ],
    ),
    "with_images": DualColumnListsProps(
        title="Product Options",
        left_title="Option A",
        right_title="Option B",
        left_items=[
            {"image": "projects/project_test_001/raw/img1.jpeg", "text": "Design A"},
            {"text": "Fast to ship"},
        ],
        right_items=[
            {"image": "projects/project_test_001/raw/img2.jpeg", "text": "Design B"},
            {"text": "Needs polish"},
        ],
    ),
}


def _preview_props() -> DualColumnListsProps:
    import os

    variant = os.environ.get("VIDEOOS_PREVIEW_VARIANT", "default")
    return PREVIEW_VARIANTS.get(variant, PREVIEW_PROPS)


def _preview_hold_seconds(props: DualColumnListsProps) -> float:
    if props.timing_mode != "absolute":
        return 0.8
    peak = 2.0
    for item in [*props.left_items, *props.right_items]:
        if isinstance(item, dict) and item.get("at_seconds") is not None:
            peak = max(peak, float(item["at_seconds"]))
    return peak + props.write_run_time + 1.0


class PreviewScene(Scene):
    def construct(self) -> None:
        props = _preview_props()
        card = build_dual_column_lists(props)
        play_dual_column_lists(self, card, props)
        self.wait(_preview_hold_seconds(props))
