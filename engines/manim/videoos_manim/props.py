"""Prop merging helpers for Manim components and scenes."""

from __future__ import annotations

import json
import os
from dataclasses import asdict, fields, is_dataclass
from pathlib import Path
from typing import Any, TypeVar

T = TypeVar("T")


def props_from_env() -> dict[str, Any]:
    """Load scene props injected by the render adaptor."""
    raw = os.environ.get("VIDEOOS_SCENE_PROPS", "{}")
    return json.loads(raw)


def props_from_mapping(props_cls: type[T], data: dict[str, Any] | None) -> T:
    """Build a props dataclass from a plain dict, ignoring unknown keys."""
    if data is None:
        return props_cls()  # type: ignore[call-arg]
    if not is_dataclass(props_cls):
        raise TypeError(f"{props_cls} must be a dataclass")
    allowed = {field.name for field in fields(props_cls)}
    filtered = {key: value for key, value in data.items() if key in allowed}
    return props_cls(**filtered)  # type: ignore[call-arg]


def merge_props(props_cls: type[T], base: T | dict[str, Any] | None, overrides: dict[str, Any] | None) -> T:
    """Merge default props with optional dict overrides."""
    if base is None:
        merged: dict[str, Any] = {}
    elif isinstance(base, dict):
        merged = dict(base)
    elif is_dataclass(base):
        merged = {field.name: getattr(base, field.name) for field in fields(base)}
    else:
        raise TypeError("base must be a dataclass instance or dict")
    if overrides:
        merged.update(overrides)
    return props_from_mapping(props_cls, merged)


def props_to_dict(props: Any) -> dict[str, Any]:
    """Serialize a props dataclass or plain dict for JSON output."""
    if is_dataclass(props) and not isinstance(props, type):
        return asdict(props)
    if isinstance(props, dict):
        return dict(props)
    raise TypeError("props must be a dataclass instance or dict")


def write_props_json(path: Path, props: Any) -> None:
    """Write props used for a component preview render."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(props_to_dict(props), indent=2) + "\n", encoding="utf-8")
