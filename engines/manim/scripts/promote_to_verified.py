"""Promote an extended component or template into the verified library."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ENGINE_ROOT = Path(__file__).resolve().parents[1]
if str(ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(ENGINE_ROOT))

from videoos_manim.paths import (  # noqa: E402
    COMPONENT_CATEGORIES,
    EXTENDED_COMPONENTS_DIR,
    EXTENDED_TEMPLATES_DIR,
    VERIFIED_COMPONENTS_DIR,
    VERIFIED_TEMPLATES_DIR,
)


def promote(
    *,
    kind: str,
    category: str,
    name: str,
    project: str,
) -> Path:
    if kind == "component":
        if category not in COMPONENT_CATEGORIES:
            raise ValueError(f"category must be one of {COMPONENT_CATEGORIES}")
        source = EXTENDED_COMPONENTS_DIR / project / category / f"{name}.py"
        target_dir = VERIFIED_COMPONENTS_DIR / category
    else:
        source = EXTENDED_TEMPLATES_DIR / project / f"{name}.py"
        target_dir = VERIFIED_TEMPLATES_DIR

    if not source.is_file():
        raise FileNotFoundError(f"extended source not found: {source}")

    target_dir.mkdir(parents=True, exist_ok=True)
    target = target_dir / f"{name}.py"
    if target.is_file():
        raise FileExistsError(f"verified target already exists: {target}")

    shutil.copy2(source, target)
    source.unlink()
    return target


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Promote an extended Manim component/template to verified/"
    )
    parser.add_argument("--kind", choices=["component", "template"], default="component")
    parser.add_argument("--category", help="animations | transitions | shapes | utilities")
    parser.add_argument("--name", required=True, help="module name without .py")
    parser.add_argument("--project", required=True, help="project folder under extended/")
    args = parser.parse_args()

    if args.kind == "component" and not args.category:
        parser.error("--category is required when --kind component")

    target = promote(
        kind=args.kind,
        category=args.category or "",
        name=args.name,
        project=args.project,
    )
    print(target)


if __name__ == "__main__":
    main()
