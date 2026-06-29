"""Tests for project scene models and change detection."""

from __future__ import annotations

import json
from pathlib import Path

from core.scenes.cleanup import finalize_scene_render, prepare_scene_for_render, purge_scene_folder
from core.scenes.adaptor import scene_fingerprint
from core.scenes.models import ProjectSceneConfig
from core.scenes.rerender import list_scene_ids, load_scene_config, scene_needs_rerender


def test_load_chapter_intro_scene(repo_root: Path) -> None:
    config_path = (
        repo_root / "projects" / "project_test_001" / "scenes" / "chapter_intro" / "config.json"
    )
    scene = load_scene_config(config_path)
    assert scene.id == "chapter_intro"
    assert scene.engine == "manim"
    assert scene.timeline.start_at_seconds == 4.5
    assert scene.props["headline"] == "Key Insight"


def test_list_scene_ids(repo_root: Path) -> None:
    ids = list_scene_ids("project_test_001", repo_root)
    assert "chapter_intro" in ids


def test_scene_fingerprint_changes_with_props(repo_root: Path) -> None:
    config_path = (
        repo_root / "projects" / "project_test_001" / "scenes" / "chapter_intro" / "config.json"
    )
    scene = load_scene_config(config_path)
    first = scene_fingerprint(scene, repo_root=repo_root)
    scene.props = {**scene.props, "headline": "Changed"}
    second = scene_fingerprint(scene, repo_root=repo_root)
    assert first != second


def test_scene_needs_rerender_when_props_change(repo_root: Path, tmp_path: Path) -> None:
    config_path = (
        repo_root / "projects" / "project_test_001" / "scenes" / "chapter_intro" / "config.json"
    )
    scene = load_scene_config(config_path)
    cache_dir = tmp_path / ".render_cache"
    cache_dir.mkdir()
    cache_path = cache_dir / "fingerprint.json"
    cache_path.write_text(
        json.dumps({"fingerprint": scene_fingerprint(scene, repo_root=repo_root)}) + "\n",
        encoding="utf-8",
    )
    scene.props["headline"] = "Different"
    assert scene_needs_rerender(scene, "project_test_001", repo_root=repo_root, force=False)


def test_prepare_scene_for_render_removes_old_artifacts(tmp_path: Path) -> None:
    scene_dir = tmp_path / "chapter_intro"
    scene_dir.mkdir()
    (scene_dir / "config.json").write_text("{}", encoding="utf-8")
    (scene_dir / "render.mp4").write_bytes(b"old")
    (scene_dir / ".manim_media").mkdir()
    (scene_dir / "render.mp4.json").write_text("{}", encoding="utf-8")

    output = prepare_scene_for_render(scene_dir)
    assert output.name == "render.mp4"
    assert not (scene_dir / "render.mp4").exists()
    assert not (scene_dir / ".manim_media").exists()
    assert (scene_dir / "config.json").is_file()


def test_finalize_scene_render_keeps_only_config_and_render(tmp_path: Path) -> None:
    scene_dir = tmp_path / "chapter_intro"
    scene_dir.mkdir()
    (scene_dir / "config.json").write_text("{}", encoding="utf-8")
    (scene_dir / "render.mp4").write_bytes(b"new")
    (scene_dir / "leftover.txt").write_text("x", encoding="utf-8")

    path = finalize_scene_render(scene_dir)
    assert path.is_file()
    assert sorted(p.name for p in scene_dir.iterdir()) == ["config.json", "render.mp4"]
