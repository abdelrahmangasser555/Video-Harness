"""
GraphNodes — hierarchical node graph with root reveal and branching children.

Animation order:
  1. Root node appears at screen center (Write / FadeIn)
  2. Root moves up and scales smaller to a header position
  3. Child nodes and edges reveal (sequential or absolute wall-clock timing)

Node styles (``node_style`` per node):
  - shape — colored shape only (no label)
  - text — label text only
  - labeled_shape — text centered inside a shape (default)
  - image — ``image`` path/URL displayed instead of text

Trees support arbitrary nesting — each node may define ``children`` recursively.

Customizable props:
  - root (dict): tree root with nested ``children``
  - timing_mode (str): sequential | absolute
  - child_at_seconds (float): default wall-clock time for nodes without ``at_seconds``
  - sequential_gap (float): pause between child reveals in sequential mode
  - root_write_run_time / child_write_run_time (float)
  - root_transition_run_time (float): move root up + scale
  - root_scale_after (float): scale applied when root moves up
  - edge_color / edge_stroke_width (str, float)
  - default_shape_color / default_text_color (str)
  - shape_font_size / label_font_size (int)
  - Background: mix in ``BackgroundWrapperProps``
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any, Literal

from manim import (
    ORIGIN,
    Circle,
    Create,
    FadeIn,
    Group,
    Line,
    Mobject,
    RoundedRectangle,
    Scene,
    Square,
    Text,
    VGroup,
    Write,
    config,
)

from components.verified.utilities.image_display import ImageDisplayProps, build_image
from components.verified.utilities.rtl_text import make_text
from components.verified.utilities.timed_reveal import TimedWriteEntry, play_timed_fades, play_timed_writes
from components.verified.wrappers.background_wrapper import BackgroundWrapperProps, add_background_to_scene

COMPONENT_NAME = "graph_nodes"
COMPONENT_CATEGORY = "animations"

TimingMode = Literal["sequential", "absolute"]
NodeStyle = Literal["shape", "text", "labeled_shape", "image"]
ShapeKind = Literal["circle", "square", "rounded"]


@dataclass
class GraphNodeSpec:
    text: str = ""
    image: str | None = None
    node_style: NodeStyle = "labeled_shape"
    shape: ShapeKind = "circle"
    shape_color: str | None = None
    text_color: str | None = None
    font_size: int | None = None
    at_seconds: float | None = None
    order: int | None = None
    children: list[GraphNodeSpec] = field(default_factory=list)


@dataclass
class GraphNodeVisual:
    spec: GraphNodeSpec
    group: Group | VGroup
    shape: Circle | Square | RoundedRectangle | None
    label: Text | None
    edge: Line | None
    children: list[GraphNodeVisual] = field(default_factory=list)
    depth: int = 0


@dataclass
class GraphNodesCard:
    root: GraphNodeVisual
    reveal_order: list[GraphNodeVisual]
    content: Group | VGroup


@dataclass
class GraphNodesProps(BackgroundWrapperProps):
    root: dict[str, Any] = field(default_factory=dict)
    timing_mode: TimingMode = "sequential"
    sequential_gap: float = 0.5
    child_at_seconds: float = 2.5
    root_write_run_time: float = 0.85
    child_write_run_time: float = 0.65
    root_transition_run_time: float = 1.0
    root_scale_after: float = 0.55
    edge_color: str = "#64748B"
    edge_stroke_width: float = 2.4
    default_shape_color: str = "#3B82F6"
    default_text_color: str = "#F8FAFC"
    shape_font_size: int = 26
    label_font_size: int = 30
    root_top_y: float = 2.35
    level_spacing: float = 2.45
    sibling_buff: float = 0.5
    min_node_width: float = 0.9


def _parse_node(raw: dict[str, Any], index: int = 0) -> GraphNodeSpec:
    children_raw = raw.get("children", [])
    children = [_parse_node(child, child_index) for child_index, child in enumerate(children_raw)]
    return GraphNodeSpec(
        text=str(raw.get("text", "")),
        image=raw.get("image"),
        node_style=raw.get("node_style", "labeled_shape"),
        shape=raw.get("shape", "circle"),
        shape_color=raw.get("shape_color"),
        text_color=raw.get("text_color"),
        font_size=raw.get("font_size"),
        at_seconds=raw.get("at_seconds"),
        order=raw.get("order", index),
        children=children,
    )


def _default_root() -> dict[str, Any]:
    return {
        "text": "Video Pipeline",
        "node_style": "labeled_shape",
        "shape": "rounded",
        "children": [
            {
                "text": "Assembly",
                "node_style": "labeled_shape",
                "shape": "circle",
                "shape_color": "#22C55E",
            },
            {
                "text": "Editing",
                "node_style": "text",
            },
            {
                "text": "Final",
                "node_style": "shape",
                "shape": "square",
                "shape_color": "#F59E0B",
            },
        ],
    }


def _make_shape(kind: ShapeKind, color: str, font_size: int) -> Circle | Square | RoundedRectangle:
    size = max(0.9, font_size / 22)
    if kind == "square":
        return Square(side_length=size * 1.15, color=color, fill_opacity=0.88, stroke_width=0)
    if kind == "rounded":
        return RoundedRectangle(
            width=size * 2.4,
            height=size * 1.15,
            corner_radius=0.18,
            color=color,
            fill_opacity=0.88,
            stroke_width=0,
        )
    return Circle(radius=size * 0.62, color=color, fill_opacity=0.88, stroke_width=0)


def _build_node_visual(spec: GraphNodeSpec, props: GraphNodesProps, depth: int = 0) -> GraphNodeVisual:
    shape_color = spec.shape_color or props.default_shape_color
    text_color = spec.text_color or props.default_text_color
    font_size = spec.font_size or (props.label_font_size if spec.node_style == "text" else props.shape_font_size)

    shape_mob: Circle | Square | RoundedRectangle | None = None
    label: Text | None = None
    image_mob = None

    if spec.node_style == "image" and spec.image:
        image_mob = build_image(
            ImageDisplayProps(
                path=spec.image,
                max_width=2.0,
                max_height=1.15,
            )
        )
    elif spec.node_style in {"shape", "labeled_shape"}:
        shape_mob = _make_shape(spec.shape, shape_color, font_size)

    if spec.node_style in {"text", "labeled_shape"} and spec.text:
        label = make_text(spec.text, font_size=font_size, color=text_color)
        if shape_mob is not None:
            label.move_to(shape_mob.get_center())

    parts: list[Any] = []
    if image_mob is not None:
        parts.append(image_mob)
    if shape_mob is not None:
        parts.append(shape_mob)
    if label is not None:
        parts.append(label)

    if image_mob is not None:
        group: Group | VGroup = Group(*parts)
    elif parts:
        group = VGroup(*parts)
    else:
        group = VGroup()
    children = [_build_node_visual(child, props, depth + 1) for child in spec.children]
    return GraphNodeVisual(
        spec=spec,
        group=group,
        shape=shape_mob,
        label=label,
        edge=None,
        children=children,
        depth=depth,
    )


def _node_layout_width(node: GraphNodeVisual, props: GraphNodesProps) -> float:
    """Width reserved for a node including its subtree."""
    own = max(node.group.width, props.min_node_width) + props.sibling_buff
    if not node.children:
        return own
    children_total = sum(_node_layout_width(child, props) for child in node.children)
    return max(own, children_total)


def _layout_subtree(
    node: GraphNodeVisual,
    props: GraphNodesProps,
    *,
    x_center: float,
    parent: GraphNodeVisual | None = None,
) -> None:
    y = props.root_top_y - node.depth * props.level_spacing
    node.group.move_to([x_center, y, 0])

    if parent is not None:
        node.edge = Line(
            parent.group.get_bottom(),
            node.group.get_top(),
            color=props.edge_color,
            stroke_width=props.edge_stroke_width,
        )

    if not node.children:
        return

    child_widths = [_node_layout_width(child, props) for child in node.children]
    total_width = sum(child_widths)
    max_span = config.frame_width - 1.0
    if total_width > max_span:
        scale = max_span / total_width
        child_widths = [width * scale for width in child_widths]
        total_width = sum(child_widths)

    cursor = x_center - total_width / 2
    for child, width in zip(node.children, child_widths, strict=False):
        child_center = cursor + width / 2
        _layout_subtree(child, props, x_center=child_center, parent=node)
        cursor += width


def _collect_reveal_order(node: GraphNodeVisual) -> list[GraphNodeVisual]:
    order: list[GraphNodeVisual] = []
    for child in node.children:
        order.append(child)
        order.extend(_collect_reveal_order(child))
    return order


def _reveal_mobject(node: GraphNodeVisual) -> Any:
    if node.spec.node_style == "image":
        return node.group
    if node.spec.node_style == "shape" and node.shape is not None:
        return node.shape
    if node.spec.node_style == "text" and node.label is not None:
        return node.label
    return node.group


def build_graph_nodes(props: GraphNodesProps | dict) -> GraphNodesCard:
    from videoos_manim.props import merge_props

    resolved = merge_props(GraphNodesProps, props, None)
    root_raw = resolved.root if resolved.root else _default_root()
    root_spec = _parse_node(root_raw)

    root_visual = _build_node_visual(root_spec, resolved, depth=0)
    _layout_subtree(root_visual, resolved, x_center=0.0)

    reveal_order = _collect_reveal_order(root_visual)
    all_groups: list[Mobject] = [root_visual.group]
    for node in reveal_order:
        if node.edge is not None:
            all_groups.append(node.edge)
        all_groups.append(node.group)

    return GraphNodesCard(
        root=root_visual,
        reveal_order=reveal_order,
        content=Group(*all_groups),
    )


def _play_labeled_shape_reveal(scene: Scene, node: GraphNodeVisual, run_time: float) -> None:
    if node.shape is not None:
        scene.play(FadeIn(node.shape), run_time=run_time * 0.55)
    if node.label is not None:
        scene.play(Write(node.label), run_time=run_time)


def _play_node_reveal(scene: Scene, node: GraphNodeVisual, run_time: float) -> None:
    if node.edge is not None:
        scene.play(Create(node.edge), run_time=run_time * 0.85)
    target = _reveal_mobject(node)
    if node.spec.node_style in {"shape", "image"}:
        scene.play(FadeIn(target), run_time=run_time)
    elif node.spec.node_style == "text":
        scene.play(Write(target), run_time=run_time)
    else:
        _play_labeled_shape_reveal(scene, node, run_time)


def play_graph_nodes(
    scene: Scene,
    card: GraphNodesCard,
    props: GraphNodesProps | dict | None = None,
) -> None:
    """Animate root at center → up + smaller → timed descendant reveals with edges."""
    from videoos_manim.props import merge_props

    resolved = merge_props(GraphNodesProps, props, None)
    add_background_to_scene(scene, resolved)

    root = card.root
    final_center = root.group.get_center().copy()

    root.group.move_to(ORIGIN)
    root.group.scale(1 / resolved.root_scale_after)

    if root.spec.node_style == "text" and root.label is not None:
        scene.play(Write(root.label), run_time=resolved.root_write_run_time)
    elif root.spec.node_style == "shape" and root.shape is not None:
        scene.play(FadeIn(root.shape), run_time=resolved.root_write_run_time)
    elif root.spec.node_style == "image":
        scene.play(FadeIn(root.group), run_time=resolved.root_write_run_time)
    else:
        _play_labeled_shape_reveal(scene, root, resolved.root_write_run_time)

    scene.play(
        root.group.animate.scale(resolved.root_scale_after).move_to(final_center),
        run_time=resolved.root_transition_run_time,
    )

    ordered = sorted(
        card.reveal_order,
        key=lambda node: node.spec.order if node.spec.order is not None else 0,
    )

    if resolved.timing_mode == "absolute":
        fade_entries: list[TimedWriteEntry] = []
        write_entries: list[TimedWriteEntry] = []
        for index, node in enumerate(ordered):
            at = node.spec.at_seconds if node.spec.at_seconds is not None else resolved.child_at_seconds + index * 1.5
            if node.edge is not None:
                fade_entries.append(
                    TimedWriteEntry(
                        mobject=node.edge,
                        at_seconds=max(at - 0.05, 0.0),
                        run_time=resolved.child_write_run_time * 0.85,
                    )
                )
            target = _reveal_mobject(node)
            if node.spec.node_style in {"shape", "image"}:
                fade_entries.append(
                    TimedWriteEntry(mobject=target, at_seconds=at, run_time=resolved.child_write_run_time)
                )
            else:
                write_entries.append(
                    TimedWriteEntry(mobject=target, at_seconds=at, run_time=resolved.child_write_run_time)
                )
        play_timed_fades(scene, fade_entries, from_scene_start=True, shift=(0.0, 0.0, 0.0))
        play_timed_writes(scene, write_entries, from_scene_start=True)
    else:
        for index, node in enumerate(ordered):
            _play_node_reveal(scene, node, resolved.child_write_run_time)
            if index < len(ordered) - 1 and resolved.sequential_gap > 0:
                scene.wait(resolved.sequential_gap)


_PREVIEW_ROOT = _default_root()

PREVIEW_PROPS = GraphNodesProps(root=_PREVIEW_ROOT)

PREVIEW_VARIANTS: dict[str, GraphNodesProps] = {
    "default": PREVIEW_PROPS,
    "grid_bg": GraphNodesProps(
        root=_PREVIEW_ROOT,
        background_style="grid",
        background_color="#0B1220",
        grid_color="#1E293B",
    ),
    "dotted_bg": GraphNodesProps(
        root=_PREVIEW_ROOT,
        background_style="dotted",
        background_color="#0F172A",
        dot_color="#334155",
    ),
    "deep_tree": GraphNodesProps(
        root={
            "text": "Architecture",
            "node_style": "labeled_shape",
            "shape": "rounded",
            "children": [
                {
                    "text": "Backend",
                    "node_style": "labeled_shape",
                    "shape_color": "#22C55E",
                    "children": [
                        {"text": "Assembly", "node_style": "text", "order": 0},
                        {"text": "Editing", "node_style": "text", "order": 1},
                    ],
                },
                {
                    "text": "Engines",
                    "node_style": "labeled_shape",
                    "shape_color": "#8B5CF6",
                    "children": [
                        {"text": "Manim", "node_style": "labeled_shape", "shape": "circle", "order": 2},
                        {"text": "Remotion", "node_style": "labeled_shape", "shape": "circle", "order": 3},
                    ],
                },
            ],
        },
    ),
    "absolute_timing": GraphNodesProps(
        timing_mode="absolute",
        root={
            "text": "Pipeline",
            "node_style": "labeled_shape",
            "shape": "rounded",
            "children": [
                {"text": "Step 1", "node_style": "labeled_shape", "at_seconds": 5.0, "order": 0},
                {"text": "Step 2", "node_style": "labeled_shape", "at_seconds": 8.0, "order": 1},
                {"text": "Step 3", "node_style": "labeled_shape", "at_seconds": 11.0, "order": 2},
            ],
        },
    ),
    "mixed_styles": GraphNodesProps(
        root={
            "text": "System",
            "node_style": "labeled_shape",
            "shape": "rounded",
            "children": [
                {"text": "", "node_style": "shape", "shape": "circle", "shape_color": "#EF4444"},
                {"text": "Docs API", "node_style": "text"},
                {"text": "Cache", "node_style": "labeled_shape", "shape": "square", "shape_color": "#0EA5E9"},
            ],
        },
    ),
    "arabic": GraphNodesProps(
        root={
            "text": "خط أنابيب الفيديو",
            "node_style": "labeled_shape",
            "shape": "rounded",
            "children": [
                {"text": "التجميع", "node_style": "labeled_shape", "shape": "circle", "shape_color": "#22C55E"},
                {"text": "التحرير", "node_style": "text"},
                {"text": "النهائي", "node_style": "labeled_shape", "shape": "square", "shape_color": "#F59E0B"},
            ],
        },
    ),
    "with_images": GraphNodesProps(
        root={
            "text": "Media Pipeline",
            "node_style": "labeled_shape",
            "shape": "rounded",
            "children": [
                {
                    "node_style": "image",
                    "image": "projects/project_test_001/raw/img1.jpeg",
                },
                {
                    "node_style": "image",
                    "image": "projects/project_test_001/raw/img2.jpeg",
                },
                {"text": "Export", "node_style": "labeled_shape", "shape": "circle"},
            ],
        },
    ),
}


def _preview_props() -> GraphNodesProps:
    import os

    variant = os.environ.get("VIDEOOS_PREVIEW_VARIANT", "default")
    return PREVIEW_VARIANTS.get(variant, PREVIEW_PROPS)


def _preview_hold_seconds(props: GraphNodesProps) -> float:
    if props.timing_mode != "absolute":
        return 0.9
    peak = props.child_at_seconds
    root_raw = props.root if props.root else _default_root()

    def walk(node: dict[str, Any]) -> None:
        nonlocal peak
        for child in node.get("children", []):
            if isinstance(child, dict):
                if child.get("at_seconds") is not None:
                    peak = max(peak, float(child["at_seconds"]))
                walk(child)

    walk(root_raw)
    return peak + props.child_write_run_time + 1.0


class PreviewScene(Scene):
    def construct(self) -> None:
        props = _preview_props()
        card = build_graph_nodes(props)
        play_graph_nodes(self, card, props)
        self.wait(_preview_hold_seconds(props))
