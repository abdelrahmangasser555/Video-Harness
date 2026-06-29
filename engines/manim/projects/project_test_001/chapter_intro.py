"""Example Manim scene — chapter title card driven by props."""

from __future__ import annotations

import json
import os

from manim import DOWN, ORIGIN, FadeIn, FadeOut, Scene, Text, VGroup


def load_props() -> dict:
    raw = os.environ.get("VIDEOOS_SCENE_PROPS", "{}")
    return json.loads(raw)


class ChapterIntroScene(Scene):
    def construct(self) -> None:
        props = load_props()
        headline = props.get("headline", "Chapter 1")
        subtitle = props.get("subtitle", "Introduction")
        accent = props.get("accentColor", "#3B82F6")

        title = Text(headline, font_size=64, color=accent)
        sub = Text(subtitle, font_size=36, color="#E5E7EB")
        group = VGroup(title, sub).arrange(DOWN, buff=0.5).move_to(ORIGIN)

        self.play(FadeIn(group, shift=DOWN * 0.3), run_time=0.8)
        self.wait(props.get("holdSeconds", 1.2))
        self.play(FadeOut(group), run_time=0.5)
