"""Video production pipeline — canonical artifacts and step boundaries."""

from core.pipeline.canon import (
    ASSEMBLED_MP4,
    CANONICAL_VIDEO_ARTIFACTS,
    EDITED_MP4,
    FINAL_MP4,
    PipelineStep,
    ProjectMode,
    SCENE_ALLOWED_FILES,
    SCENE_RENDER_FILE,
    base_video_for_final,
    canonical_path,
    canonical_scene_render_path,
    detect_project_mode,
    scene_cache_dir,
    scene_dir,
    scene_scratch_dir,
)

__all__ = [
    "ASSEMBLED_MP4",
    "CANONICAL_VIDEO_ARTIFACTS",
    "EDITED_MP4",
    "FINAL_MP4",
    "PipelineStep",
    "ProjectMode",
    "SCENE_ALLOWED_FILES",
    "SCENE_RENDER_FILE",
    "base_video_for_final",
    "canonical_path",
    "canonical_scene_render_path",
    "detect_project_mode",
    "scene_cache_dir",
    "scene_dir",
    "scene_scratch_dir",
]
