"""Load project scenes, detect changes, and rerender via engine adaptor."""

from __future__ import annotations

import json
from pathlib import Path

from core.scenes.adaptor import render_scene, scene_fingerprint
from core.scenes.models import ProjectSceneConfig, ProjectScenesIndex

REPO_ROOT = Path(__file__).resolve().parents[3]


def project_dir(project_name: str, repo_root: Path | None = None) -> Path:
    return (repo_root or REPO_ROOT) / "projects" / project_name


def scene_config_path(project_name: str, scene_id: str, repo_root: Path | None = None) -> Path:
    return project_dir(project_name, repo_root) / "scenes" / scene_id / "config.json"


def load_scene_config(path: Path) -> ProjectSceneConfig:
    data = json.loads(path.read_text(encoding="utf-8"))
    return ProjectSceneConfig.model_validate(data)


def list_scene_ids(project_name: str, repo_root: Path | None = None) -> list[str]:
    root = project_dir(project_name, repo_root)
    index_path = root / "scenes.json"
    if index_path.is_file():
        index = ProjectScenesIndex.model_validate_json(index_path.read_text(encoding="utf-8"))
        return index.scenes

    scenes_dir = root / "scenes"
    if not scenes_dir.is_dir():
        return []
    return sorted(
        child.name
        for child in scenes_dir.iterdir()
        if child.is_dir() and (child / "config.json").is_file()
    )


def fingerprint_cache_path(project_name: str, scene_id: str, repo_root: Path | None = None) -> Path:
    from core.pipeline.canon import scene_cache_dir

    root = repo_root or REPO_ROOT
    return scene_cache_dir(root / "projects" / project_name, scene_id) / "fingerprint.json"


def load_cached_fingerprint(cache_path: Path) -> str | None:
    if not cache_path.is_file():
        return None
    data = json.loads(cache_path.read_text(encoding="utf-8"))
    return data.get("fingerprint")


def save_cached_fingerprint(cache_path: Path, fingerprint: str) -> None:
    cache_path.parent.mkdir(parents=True, exist_ok=True)
    cache_path.write_text(
        json.dumps({"fingerprint": fingerprint}, indent=2) + "\n",
        encoding="utf-8",
    )


def scene_needs_rerender(
    scene: ProjectSceneConfig,
    project_name: str,
    *,
    repo_root: Path | None = None,
    force: bool = False,
) -> bool:
    if force:
        return True
    root = repo_root or REPO_ROOT
    current = scene_fingerprint(scene, repo_root=root)
    cached = load_cached_fingerprint(fingerprint_cache_path(project_name, scene.id, root))
    render_path = root / scene.render.path
    if not render_path.is_file():
        return True
    return cached != current


def rerender_project_scenes(
    project_name: str,
    *,
    scene_id: str | None = None,
    force: bool = False,
    compose: bool = False,
    repo_root: Path | None = None,
) -> list[str]:
    """Rerender changed scenes. Returns list of scene ids that were rendered."""
    root = repo_root or REPO_ROOT
    scene_ids = [scene_id] if scene_id else list_scene_ids(project_name, root)
    rendered: list[str] = []

    for sid in scene_ids:
        config_path = scene_config_path(project_name, sid, root)
        if not config_path.is_file():
            continue
        scene = load_scene_config(config_path)
        if not scene_needs_rerender(scene, project_name, repo_root=root, force=force):
            continue

        render_scene(scene, project_name=project_name, repo_root=root)
        fingerprint = scene_fingerprint(scene, repo_root=root)
        save_cached_fingerprint(
            fingerprint_cache_path(project_name, sid, root),
            fingerprint,
        )

        scene.render.checksum = fingerprint
        config_path.write_text(
            scene.model_dump_json(indent=2, by_alias=True) + "\n",
            encoding="utf-8",
        )
        rendered.append(sid)

    if compose and rendered:
        # Final mux back into project video uses core composition (Phase 5).
        pass

    return rendered


def main() -> None:
    import typer

    def _rerender(
        project: str = typer.Option(..., "--project", "-p"),
        scene: str | None = typer.Option(None, "--scene", "-s"),
        force: bool = typer.Option(False, "--force"),
        compose: bool = typer.Option(False, "--compose"),
    ) -> None:
        rendered = rerender_project_scenes(
            project,
            scene_id=scene,
            force=force,
            compose=compose,
        )
        if not rendered:
            typer.echo("No scenes needed rerendering.")
            raise typer.Exit(0)
        typer.echo(f"Rendered: {', '.join(rendered)}")

    typer.run(_rerender)


if __name__ == "__main__":
    main()
