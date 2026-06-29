"""Tests for Manim component utilities."""

from __future__ import annotations

import sys
from pathlib import Path

MANIM_ROOT = Path(__file__).resolve().parents[1]
if str(MANIM_ROOT) not in sys.path:
    sys.path.insert(0, str(MANIM_ROOT))

from components.verified.utilities.calculus_labels import power_rule_derivative_latex
from components.verified.utilities.interpolation import lerp, smoothstep
from videoos_manim.props import merge_props
from components.verified.animations.fade_in_title import FadeInTitleProps


def test_power_rule_latex() -> None:
    assert "3x^2" in power_rule_derivative_latex("x", 3)


def test_interpolation() -> None:
    assert lerp(0, 10, 0.5) == 5.0
    assert smoothstep(0.5) == 0.5


def test_merge_props() -> None:
    props = merge_props(FadeInTitleProps, None, {"headline": "Test"})
    assert props.headline == "Test"
