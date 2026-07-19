"""
RtlText — Arabic/RTL display helpers for Manim Text mobjects.

Manim renders Arabic via Pango/HarfBuzz in **logical order** (as typed).
Do not run ``bidi.get_display`` — that breaks joining and direction in Pango.

For mixed markers (bullets, numbers) with Arabic body text, use
``make_list_line`` so the marker and body are separate mobjects.

Functions:
  - contains_arabic(text)
  - prepare_display_text(text) — passthrough logical Arabic for Pango
  - make_text(text, **kwargs) — drop-in Text factory
  - make_list_line(marker, text, **kwargs) — bullet/number + body with RTL layout
"""

from __future__ import annotations

import re
from dataclasses import fields, is_dataclass
from typing import Any, Literal

from manim import RIGHT, Text, VGroup

COMPONENT_NAME = "rtl_text"
COMPONENT_CATEGORY = "utilities"

_ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")

DEFAULT_ARABIC_FONT = "sans-serif"


def contains_arabic(text: str) -> bool:
    """Return True when the string includes Arabic script characters."""
    return bool(_ARABIC_RE.search(text))


def detect_text_align(*texts: str) -> Literal["left", "right"]:
    """Return ``right`` when any non-empty string contains Arabic, else ``left``."""
    if any(contains_arabic(text) for text in texts if text):
        return "right"
    return "left"


def prepare_display_text(text: str, *, rtl: bool | None = None) -> str:
    """Return text ready for Manim ``Text`` (logical order for Pango bidi)."""
    if not text:
        return text
    return text


def resolve_text_font(text: str, font: str | None = None) -> str | None:
    """Pick a font that joins Arabic glyphs correctly."""
    if font:
        return font
    if contains_arabic(text):
        return DEFAULT_ARABIC_FONT
    return None


def make_text(
    text: str,
    *,
    font: str | None = None,
    rtl: bool | None = None,
    disable_ligatures: bool = False,
    **kwargs: Any,
) -> Text:
    """Create a Manim Text mobject with Arabic-aware font selection."""
    display = prepare_display_text(text, rtl=rtl)
    text_kwargs = dict(kwargs)
    resolved_font = resolve_text_font(text, font)
    if resolved_font is not None:
        text_kwargs["font"] = resolved_font
    return Text(display, disable_ligatures=disable_ligatures, **text_kwargs)


def make_list_line(
    body: str,
    *,
    marker: str = "",
    style: Literal["bullet", "numbered", "none"] = "bullet",
    number_label: str = "",
    font_size: int = 34,
    color: str = "#E2E8F0",
    font: str | None = None,
    buff: float = 0.2,
    **kwargs: Any,
) -> Text | VGroup:
    """Build one list row; Arabic rows place the marker on the visual right."""
    if style == "none":
        return make_text(body, font_size=font_size, color=color, font=font, **kwargs)

    if style == "numbered":
        label = number_label
    else:
        label = marker or "•"

    if not label:
        return make_text(body, font_size=font_size, color=color, font=font, **kwargs)

    if not contains_arabic(body):
        prefix = f"{label} " if label else ""
        return make_text(f"{prefix}{body}", font_size=font_size, color=color, font=font, **kwargs)

    body_mob = make_text(body, font_size=font_size, color=color, font=font, **kwargs)
    if not label:
        return body_mob
    marker_mob = make_text(label, font_size=font_size, color=color, font=font, **kwargs)
    return VGroup(body_mob, marker_mob).arrange(RIGHT, buff=buff)


def apply_rtl_to_props(props: Any, text_fields: set[str] | None = None) -> Any:
    """Return a copy of props with RTL string fields normalized (dataclass in/out)."""
    if not is_dataclass(props) or isinstance(props, type):
        raise TypeError("props must be a dataclass instance")

    allowed = text_fields or {field.name for field in fields(props) if field.type in (str, "str", str | None)}
    updates: dict[str, Any] = {}
    for field in fields(props):
        if field.name not in allowed:
            continue
        value = getattr(props, field.name)
        if isinstance(value, str) and value:
            updates[field.name] = prepare_display_text(value)
    if not updates:
        return props

    merged = {field.name: getattr(props, field.name) for field in fields(props)}
    merged.update(updates)
    return type(props)(**merged)
