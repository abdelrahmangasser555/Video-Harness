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
                "headline_color": raw.get("accentColor", raw.get("headlineColor", "#F8FAFC")),
                "subtitle_color": raw.get("subtitleColor", "#CBD5E1"),
                "background_color": raw.get("backgroundColor", "#0F172A"),
                "background_style": raw.get("backgroundStyle", "grid"),
                "write_run_time": raw.get("fadeInSeconds", 1.0),
                "zoom_in_after": raw.get("zoomInAfter", True),
                "zoom_scale": raw.get("zoomScale", 2.2),
            },
        )
        card = build_fade_in_title(title_props)
        play_fade_in_title(self, card, title_props)
        self.wait(float(raw.get("holdSeconds", 0.6)))
        self.play(FadeOut(card.root), run_time=0.45)
