"""Render a Manim scene for a VideoOS project with optional props JSON."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import subprocess
import sys
from pathlib import Path

ENGINE_ROOT = Path(__file__).resolve().parents[1]
if str(ENGINE_ROOT) not in sys.path:
    sys.path.insert(0, str(ENGINE_ROOT))
PROJECTS_DIR = ENGINE_ROOT / "projects"

QUALITY_DIRS = {
    "l": "480p15",
    "m": "720p30",
    "h": "1080p60",
    "p": "1440p60",
    "k": "2160p60",
}


def _load_props(props_path: Path | None) -> dict:
    if props_path is None or not props_path.is_file():
        return {}
    return json.loads(props_path.read_text(encoding="utf-8"))


def _scene_module_path(project: str, scene_id: str) -> Path:
    path = PROJECTS_DIR / project / f"{scene_id}.py"
    if not path.is_file():
        raise FileNotFoundError(f"manim scene source not found: {path}")
    return path


def _class_name(scene_id: str) -> str:
    parts = [part.capitalize() for part in scene_id.replace("-", "_").split("_") if part]
    return "".join(parts) + "Scene"


def _find_rendered_file(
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


def render_scene(
    *,
    project: str,
    scene_id: str,
    output_path: Path,
    props_path: Path | None = None,
    media_dir: Path | None = None,
    quality: str = "m",
) -> Path:
    module_path = _scene_module_path(project, scene_id)
    class_name = _class_name(scene_id)
    props = _load_props(props_path)

    output_path = output_path.resolve()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    scratch = media_dir or (output_path.parent / ".manim_media")
    if scratch.is_dir():
        shutil.rmtree(scratch, ignore_errors=True)
    scratch.mkdir(parents=True, exist_ok=True)

    env = os.environ.copy()
    env["VIDEOOS_SCENE_PROPS"] = json.dumps(props)
    env["VIDEOOS_PROJECT"] = project
    env["VIDEOOS_SCENE_ID"] = scene_id

    quality_flag = f"-q{quality}"
    cmd = [
        sys.executable,
        "-m",
        "manim",
        "render",
        quality_flag,
        "--format",
        "mp4",
        "--media_dir",
        str(scratch),
        "--output_file",
        output_path.stem,
        str(module_path),
        class_name,
    ]
    subprocess.run(cmd, cwd=ENGINE_ROOT, env=env, check=True)

    rendered = _find_rendered_file(scratch, module_path.stem, quality, output_path.stem)
    if rendered is None:
        raise FileNotFoundError(f"manim did not produce expected output near {scratch}")

    if rendered.resolve() != output_path.resolve():
        if output_path.is_file():
            output_path.unlink()
        shutil.copy2(rendered, output_path)

    shutil.rmtree(scratch, ignore_errors=True)
    return output_path


def main() -> None:
    parser = argparse.ArgumentParser(description="Render a VideoOS Manim scene")
    parser.add_argument("--project", required=True)
    parser.add_argument("--scene", required=True, dest="scene_id")
    parser.add_argument("--props", type=Path, default=None)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--media-dir", type=Path, default=None, dest="media_dir")
    parser.add_argument("--quality", choices=["l", "m", "h", "p", "k"], default="m")
    args = parser.parse_args()
    path = render_scene(
        project=args.project,
        scene_id=args.scene_id,
        output_path=args.output,
        props_path=args.props,
        media_dir=args.media_dir,
        quality=args.quality,
    )
    print(path)


if __name__ == "__main__":
    main()
