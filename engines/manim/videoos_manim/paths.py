"""Filesystem paths for the Manim engine library layers."""

from __future__ import annotations

from pathlib import Path

ENGINE_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ENGINE_ROOT.parent.parent

COMPONENTS_DIR = ENGINE_ROOT / "components"
VERIFIED_COMPONENTS_DIR = COMPONENTS_DIR / "verified"
EXTENDED_COMPONENTS_DIR = COMPONENTS_DIR / "extended"
RENDERS_DIR = COMPONENTS_DIR / "renders"

TEMPLATES_DIR = ENGINE_ROOT / "templates"
VERIFIED_TEMPLATES_DIR = TEMPLATES_DIR / "verified"
EXTENDED_TEMPLATES_DIR = TEMPLATES_DIR / "extended"

COMPONENT_CATEGORIES = ("animations", "statistics", "transitions", "shapes", "utilities", "wrappers")
