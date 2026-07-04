"""
RtlText — Arabic/RTL display helpers for Manim Text mobjects.

Arabic strings passed through props are reshaped and bidirectionally reordered
before rendering so they display correctly in Manim ``Text()``.

Functions:
  - contains_arabic(text) — detect Arabic script in a string
  - prepare_display_text(text) — reshape + bidi reorder when Arabic is present
  - make_text(text, **kwargs) — drop-in ``Text`` factory with RTL handling
  - apply_rtl_to_props(props, text_fields) — normalize selected string props on a dataclass
"""

from __future__ import annotations

import re
from dataclasses import fields, is_dataclass
from typing import Any

import arabic_reshaper
from bidi.algorithm import get_display
from manim import Text

COMPONENT_NAME = "rtl_text"
COMPONENT_CATEGORY = "utilities"

_ARABIC_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF\uFB50-\uFDFF\uFE70-\uFEFF]")

DEFAULT_ARABIC_FONT = "Arial"


def contains_arabic(text: str) -> bool:
    """Return True when the string includes Arabic script characters."""
    return bool(_ARABIC_RE.search(text))


def prepare_display_text(text: str, *, rtl: bool | None = None) -> str:
    """Reshape and reorder text for correct RTL display in Manim."""
    if not text:
        return text
    use_rtl = contains_arabic(text) if rtl is None else rtl
    if not use_rtl:
        return text
    reshaped = arabic_reshaper.reshape(text)
    return get_display(reshaped)


def resolve_text_font(text: str, font: str | None = None) -> str | None:
    """Pick an Arabic-capable font when the string contains Arabic."""
    if font is not None:
        return font
    if contains_arabic(text):
        return DEFAULT_ARABIC_FONT
    return None


def make_text(
    text: str,
    *,
    font: str | None = None,
    rtl: bool | None = None,
    **kwargs: Any,
) -> Text:
    """Create a Manim Text mobject with automatic Arabic RTL shaping."""
    display = prepare_display_text(text, rtl=rtl)
    text_kwargs = dict(kwargs)
    resolved_font = resolve_text_font(text, font)
    if resolved_font is not None:
        text_kwargs["font"] = resolved_font
    return Text(display, **text_kwargs)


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
