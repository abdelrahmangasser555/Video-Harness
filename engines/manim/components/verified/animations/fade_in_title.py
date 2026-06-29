"""
FadeInTitle — two-line title block that fades and slides up into place.

Use for chapter headers, section intros, and key statement cards.

Customizable props:
  - headline (str): primary title text
  - subtitle (str | None): optional second line; hidden when None
  - accent_color (str): headline hex color
  - subtitle_color (str): subtitle hex color
  - headline_font_size (int): headline font size
  - subtitle_font_size (int): subtitle font size
  - buff (float): vertical gap between lines
  - run_time (float): entrance animation duration
"""

from __future__ import annotations

from dataclasses import dataclass

from manim import DOWN, FadeIn, Scene, Text, VGroup

COMPONENT_NAME = "fade_in_title"
COMPONENT_CATEGORY = "animations"


@dataclass
class FadeInTitleProps:
    headline: str = "Chapter Title"
    subtitle: str | None = "Subtitle"
    accent_color: str = "#3B82F6"
    subtitle_color: str = "#E5E7EB"
    headline_font_size: int = 64
    subtitle_font_size: int = 36
    buff: float = 0.5
    run_time: float = 0.8


def build_fade_in_title(props: FadeInTitleProps | dict) -> VGroup:
    from videoos_manim.props import merge_props

    resolved = merge_props(FadeInTitleProps, props, None)
    headline = Text(
        resolved.headline,
        font_size=resolved.headline_font_size,
        color=resolved.accent_color,
    )
    items = [headline]
    if resolved.subtitle:
        items.append(
            Text(
                resolved.subtitle,
                font_size=resolved.subtitle_font_size,
                color=resolved.subtitle_color,
            )
        )
    return VGroup(*items).arrange(DOWN, buff=resolved.buff)


def play_fade_in_title(scene: Scene, group: VGroup, *, run_time: float | None = None) -> None:
    duration = run_time if run_time is not None else 0.8
    scene.play(FadeIn(group, shift=DOWN * 0.35), run_time=duration)


PREVIEW_PROPS = FadeInTitleProps(headline="Fade In Title", subtitle="Verified component")


class PreviewScene(Scene):
    def construct(self) -> None:
        group = build_fade_in_title(PREVIEW_PROPS)
        play_fade_in_title(self, group, run_time=PREVIEW_PROPS.run_time)
        self.wait(0.8)
