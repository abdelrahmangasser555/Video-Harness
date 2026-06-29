"""Keep each scene folder to a single render artifact: render.mp4."""

from __future__ import annotations

import shutil
from pathlib import Path

from core.pipeline.canon import SCENE_ALLOWED_FILES, SCENE_CONFIG_FILE, SCENE_RENDER_FILE


def purge_scene_folder(scene_dir: Path, *, keep_render: bool = False) -> None:
    """Remove all files and directories in a scene folder except config.json.

    When ``keep_render`` is True, ``render.mp4`` is also preserved (post-render cleanup).
    """
    if not scene_dir.is_dir():
        return

    allowed = {SCENE_CONFIG_FILE}
    if keep_render:
        allowed.add(SCENE_RENDER_FILE)

    for item in list(scene_dir.iterdir()):
        if item.name in allowed:
            continue
        if item.is_dir():
            shutil.rmtree(item, ignore_errors=True)
        elif item.is_file():
            item.unlink(missing_ok=True)


def prepare_scene_for_render(scene_dir: Path) -> Path:
    """Delete every prior artifact including the old render.mp4. Returns output path."""
    purge_scene_folder(scene_dir, keep_render=False)
    scene_dir.mkdir(parents=True, exist_ok=True)
    return scene_dir / SCENE_RENDER_FILE


def finalize_scene_render(scene_dir: Path) -> Path:
    """After a successful render, remove all leftovers. Only config.json + render.mp4 remain."""
    render_path = scene_dir / SCENE_RENDER_FILE
    if not render_path.is_file():
        raise FileNotFoundError(f"scene render missing after engine run: {render_path}")
    purge_scene_folder(scene_dir, keep_render=True)
    return render_path


def assert_scene_folder_clean(scene_dir: Path) -> None:
    """Raise if unexpected files exist in a scene directory."""
    if not scene_dir.is_dir():
        return
    extras = [
        item.name
        for item in scene_dir.iterdir()
        if item.name not in SCENE_ALLOWED_FILES
    ]
    if extras:
        raise RuntimeError(
            f"scene folder {scene_dir} contains disallowed artifacts: {', '.join(sorted(extras))}"
        )
