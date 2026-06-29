"""
PropsMerge — re-export prop helpers for component authors.

Utility module documenting the standard way to accept dict or dataclass props.
See ``videoos_manim.props`` for implementation.
"""

from __future__ import annotations

from videoos_manim.props import merge_props, props_from_env, props_from_mapping

COMPONENT_NAME = "props_merge"
COMPONENT_CATEGORY = "utilities"

__all__ = ["merge_props", "props_from_env", "props_from_mapping"]
