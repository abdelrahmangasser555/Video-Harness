"""Example project scene — uses verified Manim components."""

from __future__ import annotations

import sys
from pathlib import Path

_ENGINE_ROOT = Path(__file__).resolve().parents[2]
if str(_ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(_ENGINE_ROOT))

from manim import FadeOut, Scene

from components.verified.animations.fade_in_title import (
    FadeInTitleProps,
    build_fade_in_title,
    play_fade_in_title,
)
from videoos_manim.props import merge_props, props_from_env


class ChapterIntroScene(Scene):
    def construct(self) -> None:
        raw = props_from_env()
        title_props = merge_props(
            FadeInTitleProps,
            None,
            {
                "headline": raw.get("headline", "Chapter 1"),
                "subtitle": raw.get("subtitle", "Introduction"),
                "accent_color": raw.get("accentColor", "#3B82F6"),
                "run_time": raw.get("fadeInSeconds", 0.8),
            },
        )
        group = build_fade_in_title(title_props)
        play_fade_in_title(self, group, run_time=title_props.run_time)
        self.wait(float(raw.get("holdSeconds", 1.2)))
        self.play(FadeOut(group), run_time=0.5)
