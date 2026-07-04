"""
TextList — centered title that moves to the top-left, then a timed text list.

Animation order:
  1. Title Write at screen center
  2. Title transitions up-left (scale down)
  3. List items Write (sequential or absolute wall-clock timing)

Items support nesting via ``children`` or explicit ``level`` (0 = top).

Customizable props:
  - title (str): heading shown first at center
  - title_color (str): title text color
  - items (list[dict]): ``text``, optional ``children``, ``level``, ``at_seconds``, ``order``
  - list_style (str): bullet | numbered | none
  - list_align (str): left | right — horizontal alignment of the list block
  - timing_mode (str): sequential | absolute
  - level_indent (float): horizontal indent per nesting level
  - right_buff / left_buff (float): screen edge padding
  - Background: mix in ``BackgroundWrapperProps``
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from manim import DOWN, LEFT, ORIGIN, RIGHT, Scene, Text, VGroup, Write, config

from components.verified.utilities.rtl_text import make_list_line, make_text
from components.verified.utilities.timed_reveal import TimedWriteEntry, play_sequential_writes, play_timed_writes
from components.verified.wrappers.background_wrapper import BackgroundWrapperProps, add_background_to_scene

COMPONENT_NAME = "text_list"
COMPONENT_CATEGORY = "animations"

TimingMode = Literal["sequential", "absolute"]
ListStyle = Literal["bullet", "numbered", "none"]
ListAlign = Literal["left", "right"]


@dataclass
class TextListItem:
    text: str
    level: int = 0
    at_seconds: float | None = None
    order: int | None = None
    children: list[TextListItem] = field(default_factory=list)


@dataclass
class TextListRow:
    spec: TextListItem
    mobject: Text | VGroup
    number_label: str


@dataclass
class TextListCard:
    root: VGroup
    title: Text
    items_group: VGroup
    rows: list[TextListRow]


@dataclass
class TextListProps(BackgroundWrapperProps):
    title: str = "Key Points"
    items: list[dict[str, Any]] = field(default_factory=list)
    list_style: ListStyle = "bullet"
    list_align: ListAlign = "right"
    timing_mode: TimingMode = "sequential"
    sequential_gap: float = 0.45
    write_run_time: float = 0.6
    title_transition_run_time: float = 0.85
    title_scale_after: float = 0.72
    title_font_size: int = 52
    item_font_size: int = 34
    title_color: str = "#F8FAFC"
    item_color: str = "#E2E8F0"
    top_buff: float = 0.55
    left_buff: float = 0.65
    right_buff: float = 0.85
    list_buff: float = 0.32
    title_to_list_buff: float = 0.42
    level_indent: float = 0.55


def _parse_item(raw: dict[str, Any], index: int, level: int = 0) -> TextListItem:
    children_raw = raw.get("children", [])
    explicit_level = raw.get("level")
    item_level = int(explicit_level) if explicit_level is not None else level
    children = [_parse_item(child, child_index, item_level + 1) for child_index, child in enumerate(children_raw)]
    return TextListItem(
        text=str(raw.get("text", "")),
        level=item_level,
        at_seconds=raw.get("at_seconds"),
        order=raw.get("order", index),
        children=children,
    )


def _flatten_items(items: list[TextListItem]) -> list[TextListItem]:
    flat: list[TextListItem] = []
    for item in items:
        flat.append(item)
        flat.extend(_flatten_items(item.children))
    return flat


def _number_label(
    counters: list[int],
    level: int,
    style: ListStyle,
    flat_index: int,
) -> str:
    if style == "none":
        return ""
    if style == "bullet":
        return "•"
    while len(counters) <= level:
        counters.append(0)
    counters[level] += 1
    for deeper in range(level + 1, len(counters)):
        counters[deeper] = 0
    parts = [str(counters[index]) for index in range(level + 1)]
    return ".".join(parts) + "."


def _title_corner_position(title: Text, props: TextListProps) -> Text:
    frame_w = config.frame_width
    frame_h = config.frame_height
    x = -frame_w / 2 + props.left_buff + title.width / 2
    y = frame_h / 2 - props.top_buff - title.height / 2
    return title.copy().move_to([x, y, 0])


def _align_list_block(group: VGroup, props: TextListProps) -> None:
    if props.list_align == "right":
        group.to_edge(RIGHT, buff=props.right_buff)
    else:
        group.to_edge(LEFT, buff=props.left_buff)


def build_text_list(props: TextListProps | dict) -> TextListCard:
    from videoos_manim.props import merge_props

    resolved = merge_props(TextListProps, props, None)
    if not resolved.items:
        resolved = merge_props(
            TextListProps,
            resolved,
            {
                "items": [
                    {"text": "Ship faster with reusable components"},
                    {"text": "Sync animations to speech timestamps"},
                    {
                        "text": "Nested planning",
                        "children": [
                            {"text": "Scene JSON timing"},
                            {"text": "Speech-aligned playback rate"},
                        ],
                    },
                ],
            },
        )

    parsed_roots = [_parse_item(raw, index) for index, raw in enumerate(resolved.items)]
    flat = _flatten_items(parsed_roots)

    title = make_text(
        resolved.title,
        font_size=resolved.title_font_size,
        color=resolved.title_color,
    )
    title.move_to(ORIGIN)

    counters: list[int] = []
    rows: list[TextListRow] = []
    row_mobjects: list[Text | VGroup] = []

    for flat_index, item in enumerate(flat):
        number_label = _number_label(counters, item.level, resolved.list_style, flat_index)
        line = make_list_line(
            item.text,
            marker="•" if resolved.list_style == "bullet" else "",
            style=resolved.list_style,
            number_label=number_label,
            font_size=resolved.item_font_size,
            color=resolved.item_color,
        )
        if item.level > 0:
            shift = LEFT * item.level * resolved.level_indent
            if resolved.list_align == "right":
                shift = RIGHT * item.level * resolved.level_indent
            line.shift(shift)
        rows.append(TextListRow(spec=item, mobject=line, number_label=number_label))
        row_mobjects.append(line)

    items_group = VGroup(*row_mobjects).arrange(DOWN, buff=resolved.list_buff, aligned_edge=RIGHT if resolved.list_align == "right" else LEFT) if row_mobjects else VGroup()

    corner_title = _title_corner_position(title, resolved)
    if row_mobjects:
        items_group.next_to(corner_title, DOWN, buff=resolved.title_to_list_buff)
        _align_list_block(items_group, resolved)

    root = VGroup(title, items_group)

    card = TextListCard(root=root, title=title, items_group=items_group, rows=rows)
    card._props = resolved  # type: ignore[attr-defined]
    card._corner_title = corner_title  # type: ignore[attr-defined]
    return card


def play_text_list(
    scene: Scene,
    card: TextListCard,
    props: TextListProps | dict | None = None,
) -> None:
    """Animate title at center → up-left → list items."""
    from videoos_manim.props import merge_props

    resolved = merge_props(TextListProps, props, None)
    add_background_to_scene(scene, resolved)

    scene.play(Write(card.title), run_time=resolved.write_run_time)

    corner_title = card._corner_title  # type: ignore[attr-defined]
    scene.play(
        card.title.animate.scale(resolved.title_scale_after).move_to(corner_title.get_center()),
        run_time=resolved.title_transition_run_time,
    )

    ordered = sorted(card.rows, key=lambda row: row.spec.order if row.spec.order is not None else 0)

    if resolved.timing_mode == "absolute":
        entries: list[TimedWriteEntry] = []
        for index, row in enumerate(ordered):
            at = row.spec.at_seconds if row.spec.at_seconds is not None else index * (resolved.write_run_time + resolved.sequential_gap)
            entries.append(
                TimedWriteEntry(
                    mobject=row.mobject,
                    at_seconds=at,
                    run_time=resolved.write_run_time,
                )
            )
        play_timed_writes(scene, entries, from_scene_start=True)
    else:
        play_sequential_writes(
            scene,
            [row.mobject for row in ordered],
            write_run_time=resolved.write_run_time,
            gap=resolved.sequential_gap,
        )


_DEFAULT_ITEMS = [
    {"text": "Ship faster with reusable components"},
    {"text": "Sync animations to speech timestamps"},
    {
        "text": "Keep scenes declarative",
        "children": [
            {"text": "Props drive timing"},
            {"text": "Engines stay isolated"},
        ],
    },
]

PREVIEW_PROPS = TextListProps(
    title="Key Points",
    list_style="bullet",
    list_align="right",
    items=_DEFAULT_ITEMS,
)

PREVIEW_VARIANTS: dict[str, TextListProps] = {
    "default": PREVIEW_PROPS,
    "numbered": TextListProps(
        title="Steps to Launch",
        title_color="#38BDF8",
        list_style="numbered",
        list_align="right",
        items=[
            {"text": "Plan the scene timing"},
            {
                "text": "Render pipeline",
                "children": [
                    {"text": "Manim scenes"},
                    {"text": "Compose on edited video"},
                ],
            },
        ],
    ),
    "plain": TextListProps(
        title="Notes",
        list_style="none",
        list_align="right",
        items=_DEFAULT_ITEMS,
    ),
    "left_align": TextListProps(
        title="Key Points",
        list_align="left",
        left_buff=1.0,
        items=_DEFAULT_ITEMS,
    ),
    "grid_bg": TextListProps(
        title="Key Points",
        background_style="grid",
        background_color="#0B1220",
        grid_color="#1E293B",
        items=_DEFAULT_ITEMS,
    ),
    "absolute_timing": TextListProps(
        title="Timed to narration",
        timing_mode="absolute",
        list_align="right",
        items=[
            {"text": "First point at 5s", "at_seconds": 5.0, "order": 0},
            {"text": "Second at 8s", "at_seconds": 8.0, "order": 1},
            {"text": "Third at 12s", "at_seconds": 12.0, "order": 2},
        ],
    ),
    "arabic": TextListProps(
        title="النقاط الرئيسية",
        title_color="#FBBF24",
        list_style="bullet",
        list_align="right",
        items=[
            {"text": "شحن أسرع باستخدام مكونات قابلة لإعادة الاستخدام"},
            {
                "text": "مزامنة الرسوم مع الكلام",
                "children": [
                    {"text": "توقيت مطلق من بداية الفيديو"},
                    {"text": "معدل تشغيل متزامن"},
                ],
            },
            {"text": "إبقاء المشاهد تصريحية عبر الخصائص"},
        ],
    ),
}


def _preview_props() -> TextListProps:
    import os

    variant = os.environ.get("VIDEOOS_PREVIEW_VARIANT", "default")
    return PREVIEW_VARIANTS.get(variant, PREVIEW_PROPS)


def _preview_hold_seconds(props: TextListProps) -> float:
    if props.timing_mode != "absolute":
        return 0.8

    def walk(raw_items: list[dict[str, Any]]) -> float:
        peak = 2.0
        for item in raw_items:
            if item.get("at_seconds") is not None:
                peak = max(peak, float(item["at_seconds"]))
            peak = max(peak, walk(item.get("children", [])))
        return peak

    return walk(props.items) + props.write_run_time + 1.0


class PreviewScene(Scene):
    def construct(self) -> None:
        props = _preview_props()
        card = build_text_list(props)
        play_text_list(self, card, props)
        self.wait(_preview_hold_seconds(props))
