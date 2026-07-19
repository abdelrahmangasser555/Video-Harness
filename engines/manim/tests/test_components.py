"""Tests for Manim component utilities."""

from __future__ import annotations

import sys
from pathlib import Path

MANIM_ROOT = Path(__file__).resolve().parents[1]
if str(MANIM_ROOT) not in sys.path:
    sys.path.insert(0, str(MANIM_ROOT))

from components.verified.utilities.calculus_labels import power_rule_derivative_latex
from components.verified.utilities.interpolation import lerp, smoothstep
from components.verified.animations.fade_in_title import FadeInTitleProps, build_fade_in_title
from videoos_manim.props import merge_props


def test_detect_text_align() -> None:
    from components.verified.utilities.rtl_text import detect_text_align

    assert detect_text_align("Hello") == "left"
    assert detect_text_align("مرحبا") == "right"


def test_rtl_text() -> None:
    from components.verified.utilities.rtl_text import contains_arabic, make_text, prepare_display_text

    assert contains_arabic("مرحبا")
    assert not contains_arabic("Hello")
    assert prepare_display_text("مرحبا") == "مرحبا"
    mob = make_text("العربية")
    assert mob is not None


def test_image_resolve() -> None:
    from components.verified.utilities.image_display import build_image, resolve_image_path

    path = resolve_image_path("projects/project_test_001/raw/img1.jpeg")
    assert path.is_file()
    image = build_image({"path": "projects/project_test_001/raw/img1.jpeg"})
    assert image.width > 0


def test_power_rule_latex() -> None:
    assert "3x^2" in power_rule_derivative_latex("x", 3)


def test_interpolation() -> None:
    assert lerp(0, 10, 0.5) == 5.0
    assert smoothstep(0.5) == 0.5


def test_merge_props() -> None:
    props = merge_props(FadeInTitleProps, None, {"headline": "Test"})
    assert props.headline == "Test"


def test_build_fade_in_title_with_grid() -> None:
    card = build_fade_in_title(
        FadeInTitleProps(headline="Hi", subtitle=None, background_style="grid")
    )
    assert card.background is not None
    assert len(card.text) == 1


def test_build_fade_in_title_dotted() -> None:
    card = build_fade_in_title(FadeInTitleProps(background_style="dotted"))
    assert card.background is not None


def test_dual_column_build() -> None:
    from components.verified.animations.dual_column_lists import (
        DualColumnListsProps,
        build_dual_column_lists,
    )

    card = build_dual_column_lists(
        DualColumnListsProps(
            left_items=[{"text": "A"}],
            right_items=[{"text": "B"}],
        )
    )
    assert len(card.left.item_mobjects) == 1
    assert len(card.right.item_mobjects) == 1


def test_dual_column_fullscreen_split() -> None:
    from components.verified.animations.dual_column_lists import (
        DualColumnListsProps,
        build_dual_column_lists,
    )

    card = build_dual_column_lists(
        DualColumnListsProps(
            layout_mode="fullscreen_split",
            left_items=[{"text": "A"}],
            right_items=[{"text": "B"}],
        )
    )
    assert card.left.background.width == card.right.background.width


def test_comparison_formatters() -> None:
    from components.verified.animations.comparison_list import (
        ComparisonListProps,
        ParsedCellValue,
        _format_boolean,
        _format_rank,
    )

    props = ComparisonListProps()
    assert _format_boolean("yes", props)[0] == "✓"
    assert _format_boolean("no", props)[0] == "✗"
    assert _format_boolean("yes", props)[2] == "#1E293B"  # neutral cell fill
    assert _format_rank(ParsedCellValue(raw="high", display="high"), {})[0] == "High"
    assert _format_rank(ParsedCellValue(raw="none", display="none"), {})[2] == "#64748B"


def test_text_list_build() -> None:
    from components.verified.animations.text_list import TextListProps, build_text_list

    card = build_text_list(
        TextListProps(
            title="Test",
            items=[{"text": "One"}, {"text": "Two"}],
            list_style="numbered",
        )
    )
    assert len(card.rows) == 2
    assert card.rows[0].number_label == "1."


def test_text_list_nested() -> None:
    from components.verified.animations.text_list import TextListProps, build_text_list

    card = build_text_list(
        TextListProps(
            items=[{"text": "Root", "children": [{"text": "Child"}]}],
            list_style="numbered",
        )
    )
    assert len(card.rows) == 2
    assert card.rows[1].number_label == "1.1."
    assert "1.1." in card.rows[1].mobject.text


def test_text_list_nested_indent() -> None:
    from components.verified.animations.text_list import TextListProps, build_text_list

    card = build_text_list(
        TextListProps(
            items=[
                {"text": "Root"},
                {
                    "text": "Branch",
                    "children": [
                        {"text": "Child A"},
                        {"text": "Child B"},
                    ],
                },
            ],
            list_style="numbered",
            list_align="left",
        )
    )
    root_x = card.rows[0].mobject.get_left()[0]
    child_x = card.rows[2].mobject.get_left()[0]
    assert child_x > root_x
    assert card.rows[2].number_label == "2.1."
    assert card.rows[3].number_label == "2.2."


def test_graph_nodes_build() -> None:
    from components.verified.animations.graph_nodes import GraphNodesProps, build_graph_nodes

    card = build_graph_nodes(
        GraphNodesProps(
            root={
                "text": "Root",
                "children": [
                    {"text": "A", "node_style": "text"},
                    {"text": "B", "node_style": "text"},
                ],
            }
        )
    )
    assert len(card.reveal_order) == 2
    assert card.root.spec.text == "Root"


def test_comparison_build() -> None:
    from components.verified.animations.comparison_list import (
        ComparisonListProps,
        build_comparison_list,
    )

    card = build_comparison_list(
        ComparisonListProps(
            rows=[
                {
                    "label": "Test",
                    "value_type": "boolean",
                    "values": ["yes", "no"],
                    "at_seconds": 1.0,
                }
            ]
        )
    )
    assert len(card.rows) == 1


def test_statistics_components_build() -> None:
    from components.verified.statistics.area_chart import AreaChartProps, build_area_chart
    from components.verified.statistics.bar_chart import BarChartProps, build_bar_chart
    from components.verified.statistics.combo_chart import ComboChartProps, build_combo_chart
    from components.verified.statistics.histogram import HistogramProps, build_histogram
    from components.verified.statistics.line_chart import LineChartProps, build_line_chart
    from components.verified.statistics.pie_chart import PieChartProps, build_pie_chart
    from components.verified.statistics.scatter_plot import ScatterPlotProps, build_scatter_plot
    from components.verified.statistics.stacked_bar_chart import StackedBarChartProps, build_stacked_bar_chart

    assert len(build_bar_chart(BarChartProps()).bars) == 4
    assert len(build_line_chart(LineChartProps()).dots) == 6
    assert build_area_chart(AreaChartProps()).area is not None
    assert len(build_pie_chart(PieChartProps()).sectors) == 4
    assert len(build_scatter_plot(ScatterPlotProps()).dots) == 8
    assert len(build_histogram(HistogramProps()).bars) == 5
    assert len(build_stacked_bar_chart(StackedBarChartProps()).stacks) == 4
    assert len(build_combo_chart(ComboChartProps()).bars) == 6
