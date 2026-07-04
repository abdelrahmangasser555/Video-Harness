"""
ImageDisplay — load local paths or URLs into Manim ImageMobject instances.

Props (dict or ``ImageDisplayProps``):
  - path (str): repo-relative file path or http(s) URL
  - width / height (float | None): target size in Manim units
  - max_width / max_height (float | None): fit inside bounds preserving aspect ratio
  - opacity (float): image opacity

Functions:
  - resolve_image_path(path) — local Path or downloaded cache file
  - build_image(props) — ImageMobject ready to add to a scene
"""

from __future__ import annotations

import hashlib
import urllib.request
from dataclasses import dataclass
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

from manim import DOWN, FadeIn, Group, ImageMobject, Scene, Text, VGroup, config

from videoos_manim.paths import ENGINE_ROOT, REPO_ROOT

COMPONENT_NAME = "image_display"
COMPONENT_CATEGORY = "utilities"

_IMAGE_CACHE_DIR = ENGINE_ROOT / "components" / "renders" / ".image_cache"
_PREVIEW_IMAGE = REPO_ROOT / "projects" / "project_test_001" / "raw" / "img1.jpeg"


@dataclass
class ImageDisplayProps:
    path: str = "projects/project_test_001/raw/img1.jpeg"
    width: float | None = None
    height: float | None = None
    max_width: float | None = 5.5
    max_height: float | None = 3.2
    opacity: float = 1.0


def _is_url(value: str) -> bool:
    parsed = urlparse(value)
    return parsed.scheme in {"http", "https"}


def resolve_image_path(path_or_url: str) -> Path:
    """Resolve a repo-relative path or download a URL to the engine image cache."""
    if _is_url(path_or_url):
        _IMAGE_CACHE_DIR.mkdir(parents=True, exist_ok=True)
        suffix = Path(urlparse(path_or_url).path).suffix or ".img"
        digest = hashlib.sha256(path_or_url.encode()).hexdigest()[:20]
        cached = _IMAGE_CACHE_DIR / f"{digest}{suffix}"
        if not cached.is_file():
            urllib.request.urlretrieve(path_or_url, cached)
        return cached

    candidate = Path(path_or_url)
    if candidate.is_file():
        return candidate.resolve()

    from_repo = (REPO_ROOT / path_or_url).resolve()
    if from_repo.is_file():
        return from_repo

    from_engine = (ENGINE_ROOT / path_or_url).resolve()
    if from_engine.is_file():
        return from_engine

    raise FileNotFoundError(f"image not found: {path_or_url}")


def _fit_image(image: ImageMobject, props: ImageDisplayProps) -> ImageMobject:
    if props.width is not None and props.height is not None:
        image.stretch_to_fit_width(props.width)
        image.stretch_to_fit_height(props.height)
        return image

    if props.width is not None:
        image.scale_to_fit_width(props.width)
    elif props.height is not None:
        image.scale_to_fit_height(props.height)
    else:
        max_w = props.max_width or config.frame_width * 0.7
        max_h = props.max_height or config.frame_height * 0.7
        if image.width > max_w:
            image.scale_to_fit_width(max_w)
        if image.height > max_h:
            image.scale_to_fit_height(max_h)
    return image


def build_image(props: ImageDisplayProps | dict[str, Any] | str) -> ImageMobject:
    """Build an ImageMobject from a path/URL string or props object."""
    from videoos_manim.props import merge_props

    if isinstance(props, str):
        resolved = ImageDisplayProps(path=props)
    else:
        resolved = merge_props(ImageDisplayProps, props, None)

    source = resolve_image_path(resolved.path)
    image = ImageMobject(str(source))
    _fit_image(image, resolved)
    image.set_opacity(resolved.opacity)
    return image


def uses_fade_in(mobject: Any) -> bool:
    """Return True when the mobject should be revealed with FadeIn instead of Write."""
    return isinstance(mobject, (ImageMobject, Group))


def build_image_item(
    raw: dict[str, Any],
    *,
    font_size: int,
    color: str,
    max_width: float = 1.9,
    max_height: float = 1.05,
    caption_font_size: int | None = None,
) -> ImageMobject | Group:
    """Build an image-only or image+caption row from an item dict."""
    from components.verified.utilities.rtl_text import make_text

    image_path = raw.get("image")
    if not image_path:
        raise ValueError("build_image_item requires an 'image' field")

    image = build_image(
        ImageDisplayProps(
            path=str(image_path),
            max_width=max_width,
            max_height=max_height,
        )
    )
    caption = str(raw.get("text", ""))
    if caption:
        label = make_text(caption, font_size=caption_font_size or max(font_size - 4, 18), color=color)
        return Group(image, label).arrange(DOWN, buff=0.12)
    return image


PREVIEW_PROPS = ImageDisplayProps(
    path="projects/project_test_001/raw/img1.jpeg",
    max_width=6.0,
    max_height=3.4,
)

PREVIEW_VARIANTS: dict[str, ImageDisplayProps] = {
    "default": PREVIEW_PROPS,
    "img2": ImageDisplayProps(path="projects/project_test_001/raw/img2.jpeg", max_width=5.0),
    "fixed_width": ImageDisplayProps(
        path="projects/project_test_001/raw/img3.jpeg",
        width=4.5,
        max_width=None,
        max_height=None,
    ),
}


def _preview_props() -> ImageDisplayProps:
    import os

    variant = os.environ.get("VIDEOOS_PREVIEW_VARIANT", "default")
    return PREVIEW_VARIANTS.get(variant, PREVIEW_PROPS)


class PreviewScene(Scene):
    def construct(self) -> None:
        props = _preview_props()
        image = build_image(props)
        self.play(FadeIn(image), run_time=0.8)
        self.wait(0.6)
