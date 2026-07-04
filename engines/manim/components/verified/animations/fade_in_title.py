"""
FadeInTitle — chapter title card with Manim Write animation, styled background, optional zoom punch.

Uses native Manim ``Write`` for title and subtitle (not custom slide fades).
Pair with ``zoom_in_on_text`` utility for the cinematic puff-in after text appears.

Customizable props:
  - headline / subtitle (str): text lines; subtitle omitted when None
  - headline_color / subtitle_color (str): text colors
  - headline_font_size / subtitle_font_size (int): text sizes
  - background_color (str): canvas fill behind text
  - background_style (str): none | solid | grid | dotted
  - grid_color / dot_color (str): pattern colors for grid/dotted backgrounds
  - buff (float): gap between title and subtitle
  - write_run_time (float): Manim Write duration for headline
  - subtitle_write_run_time (float): Write duration for subtitle
  - zoom_in_after (bool): run zoom punch-in after text is written
  - zoom_scale / zoom_run_time (float): passed to zoom_in_on_text utility
"""

from __future__ import annotations

from dataclasses import dataclass

from manim import DOWN, Scene, Text, VGroup, Write

from components.verified.utilities.backgrounds import BackgroundStyle, build_scene_background
from components.verified.utilities.rtl_text import make_text

COMPONENT_NAME = "fade_in_title"
COMPONENT_CATEGORY = "animations"


@dataclass
class TitleCard:
    """Built title card — background layer + text group + combined root."""

    root: VGroup
    background: VGroup | None
    text: VGroup


@dataclass
class FadeInTitleProps:
    headline: str = "Chapter 1"
    subtitle: str | None = "Introduction"
    headline_color: str = "#F8FAFC"
    subtitle_color: str = "#CBD5E1"
    headline_font_size: int = 72
    subtitle_font_size: int = 40
    background_color: str = "#0F172A"
    background_style: BackgroundStyle = "grid"
    grid_color: str = "#334155"
    dot_color: str = "#475569"
    dot_spacing: float = 0.45
    buff: float = 0.55
    write_run_time: float = 1.0
    subtitle_write_run_time: float = 0.75
    zoom_in_after: bool = True
    zoom_scale: float = 2.2
    zoom_run_time: float = 1.1
    zoom_hold_before: float = 0.2


def build_fade_in_title(props: FadeInTitleProps | dict) -> TitleCard:
    from videoos_manim.props import merge_props

    resolved = merge_props(FadeInTitleProps, props, None)

    background = build_scene_background(
        style=resolved.background_style,
        color=resolved.background_color,
        grid_color=resolved.grid_color,
        dot_color=resolved.dot_color,
        dot_spacing=resolved.dot_spacing,
    )

    headline = make_text(
        resolved.headline,
        font_size=resolved.headline_font_size,
        color=resolved.headline_color,
    )
    text_parts = [headline]
    if resolved.subtitle:
        text_parts.append(
            make_text(
                resolved.subtitle,
                font_size=resolved.subtitle_font_size,
                color=resolved.subtitle_color,
            )
        )
    text = VGroup(*text_parts).arrange(DOWN, buff=resolved.buff)

    if background is not None:
        root = VGroup(background, text)
    else:
        root = VGroup(text)

    return TitleCard(root=root, background=background, text=text)


def play_fade_in_title(scene: Scene, card: TitleCard, props: FadeInTitleProps | dict | None = None) -> None:
    """Animate title card with Manim Write, optionally followed by zoom punch-in."""
    from videoos_manim.props import merge_props

    resolved = merge_props(FadeInTitleProps, props, None)

    if card.background is not None:
        scene.add(card.background)

    headline = card.text[0]
    scene.play(Write(headline), run_time=resolved.write_run_time)

    if len(card.text) > 1:
        scene.play(Write(card.text[1]), run_time=resolved.subtitle_write_run_time)

    if resolved.zoom_in_after:
        from components.verified.utilities.zoom_in_on_text import (
            ZoomInOnTextProps,
            play_zoom_in_on_text,
        )

        zoom_target = (
            VGroup(card.background, card.text)
            if card.background is not None
            else card.text
        )
        play_zoom_in_on_text(
            scene,
            zoom_target,
            background=card.background,
            text=card.text,
            props=ZoomInOnTextProps(
                zoom_scale=resolved.zoom_scale,
                run_time=resolved.zoom_run_time,
                fade_background=True,
                hold_before_zoom=resolved.zoom_hold_before,
            ),
        )


PREVIEW_PROPS = FadeInTitleProps(
    headline="Chapter 1",
    subtitle="Introduction",
    background_style="grid",
    headline_color="#F8FAFC",
    subtitle_color="#94A3B8",
    zoom_in_after=True,
)

PREVIEW_VARIANTS: dict[str, FadeInTitleProps] = {
    "default": PREVIEW_PROPS,
    "arabic": FadeInTitleProps(
        headline="الفصل الأول",
        subtitle="مقدمة في أتمتة الفيديو",
        background_style="grid",
        headline_color="#F8FAFC",
        subtitle_color="#94A3B8",
        zoom_in_after=True,
    ),
}


def _preview_props() -> FadeInTitleProps:
    import os

    variant = os.environ.get("VIDEOOS_PREVIEW_VARIANT", "default")
    return PREVIEW_VARIANTS.get(variant, PREVIEW_PROPS)


class PreviewScene(Scene):
    def construct(self) -> None:
        props = _preview_props()
        card = build_fade_in_title(props)
        play_fade_in_title(self, card, props)
        self.wait(0.4)
