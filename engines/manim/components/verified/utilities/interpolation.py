"""
Interpolation — numeric easing helpers for updaters and manual animations.

Pure utility (no animation). Use when you need smooth values over time.

Functions:
  - lerp(a, b, t) -> float
  - smoothstep(t) -> float
  - clamp(value, low, high) -> float
"""

from __future__ import annotations

COMPONENT_NAME = "interpolation"
COMPONENT_CATEGORY = "utilities"


def lerp(a: float, b: float, t: float) -> float:
    """Linear interpolation between a and b."""
    return a + (b - a) * t


def smoothstep(t: float) -> float:
    """Hermite smoothstep on [0, 1] (clamped)."""
    t = clamp(t, 0.0, 1.0)
    return t * t * (3 - 2 * t)


def clamp(value: float, low: float, high: float) -> float:
    """Clamp value to [low, high]."""
    return max(low, min(high, value))
