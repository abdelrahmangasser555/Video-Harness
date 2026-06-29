"""Discover verified and extended Manim components."""

from __future__ import annotations

import importlib.util
from dataclasses import dataclass
from pathlib import Path

from videoos_manim.paths import (
    COMPONENT_CATEGORIES,
    EXTENDED_COMPONENTS_DIR,
    VERIFIED_COMPONENTS_DIR,
)


@dataclass(frozen=True)
class ComponentRef:
    name: str
    category: str
    path: Path
    tier: str  # verified | extended


def _iter_component_files(root: Path, tier: str) -> list[ComponentRef]:
    refs: list[ComponentRef] = []
    if not root.is_dir():
        return refs
    for category in COMPONENT_CATEGORIES:
        category_dir = root / category
        if tier == "extended":
            for project_dir in category_dir.iterdir() if category_dir.is_dir() else []:
                if not project_dir.is_dir():
                    continue
                for module in project_dir.glob("*.py"):
                    if module.name.startswith("_"):
                        continue
                    refs.append(
                        ComponentRef(
                            name=module.stem,
                            category=category,
                            path=module,
                            tier=tier,
                        )
                    )
        elif category_dir.is_dir():
            for module in category_dir.glob("*.py"):
                if module.name.startswith("_"):
                    continue
                refs.append(
                    ComponentRef(
                        name=module.stem,
                        category=category,
                        path=module,
                        tier=tier,
                    )
                )
    return refs


def list_verified_components() -> list[ComponentRef]:
    return _iter_component_files(VERIFIED_COMPONENTS_DIR, "verified")


def list_extended_components(project: str | None = None) -> list[ComponentRef]:
    refs = _iter_component_files(EXTENDED_COMPONENTS_DIR, "extended")
    if project is None:
        return refs
    prefix = EXTENDED_COMPONENTS_DIR
    return [ref for ref in refs if project in ref.path.relative_to(prefix).parts]


def load_component_module(ref: ComponentRef):
    import sys

    module_name = f"videoos_component.{ref.tier}.{ref.category}.{ref.name}"
    spec = importlib.util.spec_from_file_location(module_name, ref.path)
    if spec is None or spec.loader is None:
        raise ImportError(f"cannot load component module: {ref.path}")
    module = importlib.util.module_from_spec(spec)
    sys.modules[module_name] = module
    spec.loader.exec_module(module)
    return module
