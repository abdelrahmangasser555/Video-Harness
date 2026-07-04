"""
TextList — centered title that moves to the top-left, then a timed text list.

Animation order:
  1. Title Write at screen center
  2. Title transitions up-left (scale down)
  3. List items Write (sequential or absolute wall-clock timing)

Customizable props:
  - title (str): heading shown first at center
  - items (list[dict]): ``text``, optional ``at_seconds``, ``order``
  - list_style (str): bullet | numbered | none
  - timing_mode (str): sequential | absolute
  - sequential_gap (float): pause between items in sequential mode
  - title_font_size / item_font_size (int)
  - title_color / item_color (str)
  - title_transition_run_time (float): move title to corner duration
  - title_scale_after (float): scale applied when title moves up-left
  - write_run_time (float): Write duration per line
  - top_buff / left_buff (float): title resting position from edges
  - Background: mix in ``BackgroundWrapperProps`` (none | solid | grid | dotted)
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from manim import DOWN, LEFT, ORIGIN, Scene, Text, UP, VGroup, Write, config

from components.verified.utilities.rtl_text import make_text
from components.verified.utilities.timed_reveal import TimedWriteEntry, play_sequential_writes, play_timed_writes
from components.verified.wrappers.background_wrapper import BackgroundWrapperProps, add_background_to_scene

COMPONENT_NAME = "text_list"
COMPONENT_CATEGORY = "animations"

TimingMode = Literal["sequential", "absolute"]
ListStyle = Literal["bullet", "numbered", "none"]


@dataclass
class TextListItem:
    text: str
    at_seconds: float | None = None
    order: int | None = None


@dataclass
class TextListCard:
    root: VGroup
    title: Text
    items_group: VGroup
    item_mobjects: list[Text]


@dataclass
class TextListProps(BackgroundWrapperProps):
    title: str = "Key Points"
    items: list[dict[str, Any]] = field(default_factory=list)
    list_style: ListStyle = "bullet"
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
    list_buff: float = 0.32
    title_to_list_buff: float = 0.42


def _parse_items(raw_items: list[dict[str, Any]]) -> list[TextListItem]:
    parsed: list[TextListItem] = []
    for index, raw in enumerate(raw_items):
        parsed.append(
            TextListItem(
                text=str(raw.get("text", "")),
                at_seconds=raw.get("at_seconds"),
                order=raw.get("order", index),
            )
        )
    return parsed


def _format_line(text: str, index: int, style: ListStyle) -> str:
    if style == "bullet":
        return f"• {text}"
    if style == "numbered":
        return f"{index + 1}. {text}"
    return text


def _title_corner_position(title: Text, props: TextListProps) -> Text:
    """Return title aligned top-left without mutating the passed mobject."""
    frame_w = config.frame_width
    frame_h = config.frame_height
    x = -frame_w / 2 + props.left_buff + title.width / 2
    y = frame_h / 2 - props.top_buff - title.height / 2
    return title.copy().move_to([x, y, 0])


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
                    {"text": "Keep scenes declarative via props"},
                ],
            },
        )

    parsed = _parse_items(resolved.items)

    title = make_text(
        resolved.title,
        font_size=resolved.title_font_size,
        color=resolved.title_color,
    )
    title.move_to(ORIGIN)

    item_mobjects: list[Text] = []
    for index, item in enumerate(parsed):
        line = _format_line(item.text, index, resolved.list_style)
        item_mobjects.append(make_text(line, font_size=resolved.item_font_size, color=resolved.item_color))

    items_group = VGroup(*item_mobjects).arrange(DOWN, buff=resolved.list_buff, aligned_edge=LEFT) if item_mobjects else VGroup()

    corner_title = _title_corner_position(title, resolved)
    if item_mobjects:
        items_group.next_to(corner_title, DOWN, buff=resolved.title_to_list_buff, aligned_edge=LEFT)
        items_group.set_x(corner_title.get_left()[0])

    root = VGroup(title, items_group)

    card = TextListCard(
        root=root,
        title=title,
        items_group=items_group,
        item_mobjects=item_mobjects,
    )
    card._parsed_items = parsed  # type: ignore[attr-defined]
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

    parsed: list[TextListItem] = card._parsed_items  # type: ignore[attr-defined]
    ordered = sorted(
        zip(parsed, card.item_mobjects, strict=False),
        key=lambda pair: pair[0].order if pair[0].order is not None else 0,
    )

    if resolved.timing_mode == "absolute":
        entries: list[TimedWriteEntry] = []
        for index, (item, mob) in enumerate(ordered):
            at = item.at_seconds if item.at_seconds is not None else index * (resolved.write_run_time + resolved.sequential_gap)
            entries.append(
                TimedWriteEntry(
                    mobject=mob,
                    at_seconds=at,
                    run_time=resolved.write_run_time,
                )
            )
        play_timed_writes(scene, entries, from_scene_start=True)
    else:
        play_sequential_writes(
            scene,
            [mob for _, mob in ordered],
            write_run_time=resolved.write_run_time,
            gap=resolved.sequential_gap,
        )


_DEFAULT_ITEMS = [
    {"text": "Ship faster with reusable components"},
    {"text": "Sync animations to speech timestamps"},
    {"text": "Keep scenes declarative via props"},
]

PREVIEW_PROPS = TextListProps(
    title="Key Points",
    list_style="bullet",
    items=_DEFAULT_ITEMS,
)

PREVIEW_VARIANTS: dict[str, TextListProps] = {
    "default": PREVIEW_PROPS,
    "numbered": TextListProps(
        title="Steps to Launch",
        list_style="numbered",
        items=[
            {"text": "Plan the scene timing"},
            {"text": "Render with Manim"},
            {"text": "Compose on edited video"},
        ],
    ),
    "plain": TextListProps(
        title="Notes",
        list_style="none",
        items=_DEFAULT_ITEMS,
    ),
    "grid_bg": TextListProps(
        title="Key Points",
        background_style="grid",
        background_color="#0B1220",
        grid_color="#1E293B",
        items=_DEFAULT_ITEMS,
    ),
    "dotted_bg": TextListProps(
        title="Key Points",
        background_style="dotted",
        background_color="#0F172A",
        dot_color="#334155",
        items=_DEFAULT_ITEMS,
    ),
    "absolute_timing": TextListProps(
        title="Timed to narration",
        timing_mode="absolute",
        list_style="bullet",
        items=[
            {"text": "First point at 5s", "at_seconds": 5.0, "order": 0},
            {"text": "Second at 8s", "at_seconds": 8.0, "order": 1},
            {"text": "Third at 12s", "at_seconds": 12.0, "order": 2},
        ],
    ),
    "arabic": TextListProps(
        title="النقاط الرئيسية",
        list_style="bullet",
        items=[
            {"text": "شحن أسرع باستخدام مكونات قابلة لإعادة الاستخدام"},
            {"text": "مزامنة الرسوم مع توقيت الكلام"},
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
    peak = 2.0
    for item in props.items:
        if isinstance(item, dict) and item.get("at_seconds") is not None:
            peak = max(peak, float(item["at_seconds"]))
    return peak + props.write_run_time + 1.0


class PreviewScene(Scene):
    def construct(self) -> None:
        props = _preview_props()
        card = build_text_list(props)
        play_text_list(self, card, props)
        self.wait(_preview_hold_seconds(props))
