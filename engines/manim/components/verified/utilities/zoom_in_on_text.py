"""
ZoomInOnText — smooth punch-in zoom on displayed text (chapter-card puff effect).

Run after text is written. Scales the composition toward the viewer while fading
the background for a cinematic "zoom into the page" feel.

Customizable props:
  - zoom_scale (float): how much to scale up (1.8–3.0 typical)
  - run_time (float): zoom duration
  - fade_background (bool): fade background during zoom
  - fade_text_at_end (bool): optionally fade text as zoom completes
  - hold_before_zoom (float): pause after text appears before zoom starts
"""

from __future__ import annotations

from dataclasses import dataclass

from manim import FadeOut, Mobject, Scene, VGroup, Wait
from manim.utils.rate_functions import smooth

COMPONENT_NAME = "zoom_in_on_text"
COMPONENT_CATEGORY = "utilities"


@dataclass
class ZoomInOnTextProps:
    zoom_scale: float = 2.2
    run_time: float = 1.1
    fade_background: bool = True
    fade_text_at_end: bool = False
    hold_before_zoom: float = 0.15


def play_zoom_in_on_text(
    scene: Scene,
    root: Mobject,
    *,
    background: Mobject | None = None,
    text: Mobject | None = None,
    props: ZoomInOnTextProps | dict | None = None,
) -> None:
    """Zoom into ``root`` (usually background + text). Pass ``background``/``text`` for selective fades."""
    from videoos_manim.props import merge_props

    resolved = merge_props(ZoomInOnTextProps, props, None)
    if resolved.hold_before_zoom > 0:
        scene.wait(resolved.hold_before_zoom)

    animations = [root.animate.scale(resolved.zoom_scale)]

    if resolved.fade_background and background is not None:
        animations.append(background.animate.set_opacity(0.0))

    scene.play(*animations, run_time=resolved.run_time, rate_func=smooth)

    if resolved.fade_text_at_end and text is not None:
        scene.play(FadeOut(text), run_time=resolved.run_time * 0.35)


PREVIEW_PROPS = ZoomInOnTextProps(zoom_scale=2.0, run_time=1.0, hold_before_zoom=0.4)


class PreviewScene(Scene):
    def construct(self) -> None:
        from manim import Text, Write

        from components.verified.utilities.backgrounds import build_scene_background

        bg = build_scene_background(style="grid", color="#0F172A")
        title = Text("Chapter 1", font_size=72, color="#F8FAFC")
        root = VGroup(bg, title) if bg is not None else VGroup(title)
        self.add(root)
        self.play(Write(title), run_time=0.9)
        play_zoom_in_on_text(
            self,
            root,
            background=bg,
            text=title,
            props=PREVIEW_PROPS,
        )
        self.wait(0.3)
