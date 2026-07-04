"""Render preview videos for verified components into components/renders/."""

from __future__ import annotations

import argparse
import os
import shutil
import sys
from pathlib import Path
from typing import Any

ENGINE_ROOT = Path(__file__).resolve().parents[1]
if str(ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(ENGINE_ROOT))

from components.registry import list_verified_components, load_component_module  # noqa: E402
from videoos_manim.manim_cli import render_manim_module  # noqa: E402
from videoos_manim.paths import RENDERS_DIR  # noqa: E402
from videoos_manim.props import write_props_json  # noqa: E402

SKIP_PREVIEW_CATEGORIES = {"utilities", "wrappers"}


def _preview_jobs(module: Any, ref_name: str) -> list[tuple[str, Any, Path, Path]]:
    """Return (variant_name, props, mp4_path, props_path) for each preview to render."""
    output_dir = RENDERS_DIR / ref_name
    output_dir.mkdir(parents=True, exist_ok=True)

    if hasattr(module, "PREVIEW_VARIANTS"):
        variants: dict[str, Any] = module.PREVIEW_VARIANTS
        jobs: list[tuple[str, Any, Path, Path]] = []
        for variant_name, variant_props in variants.items():
            suffix = "" if variant_name == "default" else f"_{variant_name}"
            jobs.append(
                (
                    variant_name,
                    variant_props,
                    output_dir / f"preview{suffix}.mp4",
                    output_dir / f"props{suffix}.json",
                )
            )
        if not jobs and hasattr(module, "PREVIEW_PROPS"):
            jobs.append(("default", module.PREVIEW_PROPS, output_dir / "preview.mp4", output_dir / "props.json"))
        return jobs

    if not hasattr(module, "PREVIEW_PROPS"):
        raise AttributeError(f"{ref_name}: components with PreviewScene must define PREVIEW_PROPS")
    return [("default", module.PREVIEW_PROPS, output_dir / "preview.mp4", output_dir / "props.json")]


def sync_renders(
    *,
    quality: str = "m",
    only: str | None = None,
    category: str | None = None,
    variant: str | None = None,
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
        if ref.category in SKIP_PREVIEW_CATEGORIES:
            module = load_component_module(ref)
            if not hasattr(module, "PreviewScene"):
                continue
        else:
            module = load_component_module(ref)
        if not hasattr(module, "PreviewScene"):
            continue

        jobs = _preview_jobs(module, ref.name)
        if variant:
            jobs = [job for job in jobs if job[0] == variant]
            if not jobs:
                print(f"No preview variant '{variant}' for {ref.name}")
                continue

        for variant_name, variant_props, output_path, props_path in jobs:
            write_props_json(props_path, variant_props)
            scratch = scratch_root / ref.name / variant_name
            prev_variant = os.environ.get("VIDEOOS_PREVIEW_VARIANT")
            os.environ["VIDEOOS_PREVIEW_VARIANT"] = variant_name
            try:
                render_manim_module(
                    ref.path,
                    "PreviewScene",
                    output_path,
                    quality=quality,
                    media_dir=scratch,
                )
            finally:
                if prev_variant is None:
                    os.environ.pop("VIDEOOS_PREVIEW_VARIANT", None)
                else:
                    os.environ["VIDEOOS_PREVIEW_VARIANT"] = prev_variant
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
    parser.add_argument("--variant", help="render a single preview variant, e.g. grid_bg")
    args = parser.parse_args()

    paths = sync_renders(
        quality=args.quality,
        only=args.only,
        category=args.category,
        variant=args.variant,
    )
    if not paths:
        print("No component previews rendered.")
    else:
        print(f"Synced {len(paths)} preview(s).")


if __name__ == "__main__":
    main()
