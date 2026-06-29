"""Run Manim CLI renders from engine scripts."""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from pathlib import Path

from videoos_manim.paths import ENGINE_ROOT

QUALITY_DIRS = {
    "l": "480p15",
    "m": "720p30",
    "h": "1080p60",
    "p": "1440p60",
    "k": "2160p60",
}


def find_rendered_file(
    media_dir: Path,
    module_stem: str,
    quality: str,
    output_stem: str,
) -> Path | None:
    quality_dir = QUALITY_DIRS.get(quality, quality)
    candidate = media_dir / "videos" / module_stem / quality_dir / f"{output_stem}.mp4"
    if candidate.is_file():
        return candidate
    matches = sorted(media_dir.rglob(f"{output_stem}.mp4"))
    return matches[-1] if matches else None


def render_manim_module(
    module_path: Path,
    scene_class: str,
    output_path: Path,
    *,
    quality: str = "m",
    media_dir: Path | None = None,
    extra_env: dict[str, str] | None = None,
) -> Path:
    """Render a Manim Scene class from a Python module to ``output_path``."""
    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    scratch = media_dir or (output_path.parent / ".manim_media")
    if scratch.is_dir():
        shutil.rmtree(scratch, ignore_errors=True)
    scratch.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    if extra_env:
        env.update(extra_env)

    cmd = [
        sys.executable,
        "-m",
        "manim",
        "render",
        f"-q{quality}",
        "--format",
        "mp4",
        "--media_dir",
        str(scratch),
        "--output_file",
        output_path.stem,
        str(module_path.resolve()),
        scene_class,
    ]
    subprocess.run(cmd, cwd=ENGINE_ROOT, check=True)

    rendered = find_rendered_file(scratch, module_path.stem, quality, output_path.stem)
    if rendered is None:
        raise FileNotFoundError(f"manim did not produce output near {scratch}")

    if rendered.resolve() != output_path.resolve():
        if output_path.is_file():
            output_path.unlink()
        shutil.copy2(rendered, output_path)

    if media_dir is None:
        shutil.rmtree(scratch, ignore_errors=True)

    return output_path
