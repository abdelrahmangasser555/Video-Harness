"""Render preview videos for verified components into components/renders/."""

from __future__ import annotations

import argparse
import shutil
import sys
from pathlib import Path

ENGINE_ROOT = Path(__file__).resolve().parents[1]
if str(ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(ENGINE_ROOT))

from components.registry import list_verified_components, load_component_module  # noqa: E402
from videoos_manim.manim_cli import render_manim_module  # noqa: E402
from videoos_manim.paths import RENDERS_DIR  # noqa: E402
from videoos_manim.props import write_props_json  # noqa: E402


def sync_renders(
    *,
    quality: str = "m",
    only: str | None = None,
    category: str | None = None,
) -> list[Path]:
    """Render PreviewScene for each verified component that defines one."""
    rendered_paths: list[Path] = []
    scratch_root = RENDERS_DIR / ".scratch"
    if scratch_root.is_dir():
        shutil.rmtree(scratch_root, ignore_errors=True)

    for ref in list_verified_components():
        if only and ref.name != only:
            continue
        if category and ref.category != category:
            continue
        if ref.category == "utilities":
            continue

        module = load_component_module(ref)
        if not hasattr(module, "PreviewScene"):
            continue
        if not hasattr(module, "PREVIEW_PROPS"):
            raise AttributeError(
                f"{ref.path}: components with PreviewScene must define PREVIEW_PROPS"
            )

        output_dir = RENDERS_DIR / ref.name
        output_dir.mkdir(parents=True, exist_ok=True)
        output_path = output_dir / "preview.mp4"
        props_path = output_dir / "props.json"
        scratch = scratch_root / ref.name

        write_props_json(props_path, module.PREVIEW_PROPS)

        render_manim_module(
            ref.path,
            "PreviewScene",
            output_path,
            quality=quality,
            media_dir=scratch,
        )
        shutil.rmtree(scratch, ignore_errors=True)
        rendered_paths.append(output_path)
        print(output_path)
        print(props_path)

    if scratch_root.is_dir():
        shutil.rmtree(scratch_root, ignore_errors=True)

    return rendered_paths


def main() -> None:
    parser = argparse.ArgumentParser(description="Sync component preview renders")
    parser.add_argument("--quality", choices=["l", "m", "h", "p", "k"], default="m")
    parser.add_argument("--only", help="render a single component by name")
    parser.add_argument("--category", help="animations | transitions | shapes")
    args = parser.parse_args()

    paths = sync_renders(quality=args.quality, only=args.only, category=args.category)
    if not paths:
        print("No component previews rendered.")
    else:
        print(f"Synced {len(paths)} preview(s).")


if __name__ == "__main__":
    main()
