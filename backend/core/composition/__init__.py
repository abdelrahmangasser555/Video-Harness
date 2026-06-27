"""Engine-independent composition utilities for VideoOS."""

from core.composition.compose import (
    compose_project,
    compose_scene,
    create_cutaway,
    freeze_frame,
    insert_scene,
    merge_scenes,
    replace_scene,
    return_from_cutaway,
    switch_camera,
)

__all__ = [
    "compose_project",
    "compose_scene",
    "create_cutaway",
    "freeze_frame",
    "insert_scene",
    "merge_scenes",
    "replace_scene",
    "return_from_cutaway",
    "switch_camera",
]
