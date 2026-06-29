"""VideoOS Manim engine — shared paths and helpers."""

from videoos_manim.paths import (
    COMPONENTS_DIR,
    ENGINE_ROOT,
    EXTENDED_COMPONENTS_DIR,
    EXTENDED_TEMPLATES_DIR,
    RENDERS_DIR,
    TEMPLATES_DIR,
    VERIFIED_COMPONENTS_DIR,
    VERIFIED_TEMPLATES_DIR,
)
from videoos_manim.props import merge_props, props_from_mapping

__all__ = [
    "COMPONENTS_DIR",
    "ENGINE_ROOT",
    "EXTENDED_COMPONENTS_DIR",
    "EXTENDED_TEMPLATES_DIR",
    "RENDERS_DIR",
    "TEMPLATES_DIR",
    "VERIFIED_COMPONENTS_DIR",
    "VERIFIED_TEMPLATES_DIR",
    "merge_props",
    "props_from_mapping",
]
