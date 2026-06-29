"""Dispatch scene renders to the correct engine with props."""

from __future__ import annotations

import hashlib
import json
import os
import shutil
import subprocess
from datetime import UTC, datetime
from pathlib import Path

from core.pipeline.canon import scene_cache_dir, scene_scratch_dir
from core.scenes.cleanup import finalize_scene_render, prepare_scene_for_render
from core.scenes.models import ProjectSceneConfig

REPO_ROOT = Path(__file__).resolve().parents[3]
MANIM_ENGINE = REPO_ROOT / "engines" / "manim"
AI_ENGINE = REPO_ROOT / "engines" / "ai"


def scene_fingerprint(scene: ProjectSceneConfig, repo_root: Path | None = None) -> str:
    """Hash scene JSON fields and engine source mtime for change detection."""
    root = repo_root or REPO_ROOT
    source = root / scene.source_path
    source_mtime = source.stat().st_mtime if source.is_file() else 0.0
    payload = {
        "id": scene.id,
        "engine": scene.engine,
        "source_path": str(scene.source_path).replace("\\", "/"),
        "timeline": scene.timeline.model_dump(),
        "transition": scene.transition.model_dump(by_alias=True),
        "props": scene.props,
        "render": {
            "width": scene.render.width,
            "height": scene.render.height,
            "fps": scene.render.fps,
        },
        "ai_provider": scene.ai_provider,
        "source_mtime": source_mtime,
    }
    encoded = json.dumps(payload, sort_keys=True, default=str)
    return hashlib.sha256(encoded.encode("utf-8")).hexdigest()


def _write_props_file(scene: ProjectSceneConfig, cache_dir: Path) -> Path:
    cache_dir.mkdir(parents=True, exist_ok=True)
    props_path = cache_dir / "props.json"
    props_path.write_text(json.dumps(scene.props, indent=2) + "\n", encoding="utf-8")
    return props_path


def _project_dir(project_name: str, repo_root: Path) -> Path:
    return repo_root / "projects" / project_name


def render_manim_scene(
    scene: ProjectSceneConfig,
    *,
    repo_root: Path | None = None,
    project_name: str,
) -> Path:
    root = repo_root or REPO_ROOT
    scene_folder = (root / scene.render.path).parent
    output_path = prepare_scene_for_render(scene_folder)
    project_dir = _project_dir(project_name, root)
    props_path = _write_props_file(scene, scene_cache_dir(project_dir, scene.id))
    scratch = scene_scratch_dir(project_dir, "manim", scene.id)
    if scratch.is_dir():
        shutil.rmtree(scratch, ignore_errors=True)

    cmd = [
        "uv",
        "run",
        "python",
        "scripts/render_scene.py",
        "--project",
        project_name,
        "--scene",
        scene.id,
        "--props",
        str(props_path),
        "--output",
        str(output_path),
        "--media-dir",
        str(scratch),
    ]
    subprocess.run(cmd, cwd=MANIM_ENGINE, check=True)

    if scratch.is_dir():
        shutil.rmtree(scratch, ignore_errors=True)

    return finalize_scene_render(scene_folder)


def render_ai_scene(
    scene: ProjectSceneConfig,
    *,
    repo_root: Path | None = None,
    project_name: str,
) -> Path:
    root = repo_root or REPO_ROOT
    scene_folder = (root / scene.render.path).parent
    output_path = prepare_scene_for_render(scene_folder)
    project_dir = _project_dir(project_name, root)
    props_path = _write_props_file(scene, scene_cache_dir(project_dir, scene.id))
    provider = scene.ai_provider or str(scene.props.get("provider", "stub"))

    cmd = [
        "npm",
        "run",
        "render",
        "--",
        "--project",
        project_name,
        "--scene",
        scene.id,
        "--props",
        str(props_path),
        "--output",
        str(output_path),
        "--provider",
        provider,
    ]
    subprocess.run(
        cmd,
        cwd=AI_ENGINE,
        check=True,
        shell=os.name == "nt",
    )

    return finalize_scene_render(scene_folder)


def render_remotion_scene(
    scene: ProjectSceneConfig,
    *,
    repo_root: Path | None = None,
    project_name: str,
) -> Path:
    raise NotImplementedError(
        "Remotion engine environment is not initialized yet. "
        "See engines/AGENTS.md."
    )


def render_scene(
    scene: ProjectSceneConfig,
    *,
    project_name: str,
    repo_root: Path | None = None,
) -> Path:
    """Render one scene through the engine adaptor."""
    dispatch = {
        "manim": render_manim_scene,
        "ai": render_ai_scene,
        "remotion": render_remotion_scene,
    }
    renderer = dispatch[scene.engine]
    output = renderer(scene, repo_root=repo_root, project_name=project_name)
    scene.render.rendered_at = datetime.now(UTC)
    return output
