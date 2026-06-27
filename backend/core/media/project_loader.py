"""Project loading and validation utilities."""

from __future__ import annotations

import json
from pathlib import Path

from core.models.project import FolderInput, PathsInput, Project, ProjectConfig, ProjectValidationResult
from core.paths import resolve_project_path

VIDEO_EXTENSIONS = {".mp4", ".mov", ".m4v", ".avi", ".mkv", ".webm"}
AUDIO_EXTENSIONS = {".wav", ".mp3", ".m4a", ".aac", ".flac"}
MEDIA_EXTENSIONS = VIDEO_EXTENSIONS | AUDIO_EXTENSIONS

REQUIRED_FILES = ("config.json", "plan.json", "plan.md")
REQUIRED_DIRECTORIES = ("raw", "scenes", "out")


def get_project(project_path: str | Path) -> Project:
    """Load a validated project object from ``project_path``."""
    root = resolve_project_path(project_path)
    validation = validate_project(root)
    if not validation.is_valid:
        missing = ", ".join(validation.missing_required_files)
        raise FileNotFoundError(f"project is missing required files: {missing}")
    return load_project(root)


def load_project(project_path: str | Path) -> Project:
    """Read ``config.json``, validate structure, and return a ``Project`` model."""
    root = resolve_project_path(project_path)
    config_path = root / "config.json"
    if not config_path.is_file():
        raise FileNotFoundError(f"config.json not found at {config_path}")

    raw_text = config_path.read_text(encoding="utf-8").strip()
    if not raw_text:
        raise ValueError(f"config.json is empty at {config_path}")

    config_data = json.loads(raw_text)
    config = ProjectConfig.model_validate(config_data)
    return Project(name=root.name, root=root, config=config)


def validate_project(project_path: str | Path) -> ProjectValidationResult:
    """Verify required project files exist and create missing directories."""
    root = resolve_project_path(project_path)
    created_directories: list[str] = []
    created_files: list[str] = []
    missing_required_files: list[str] = []

    for directory_name in REQUIRED_DIRECTORIES:
        directory = root / directory_name
        if not directory.exists():
            directory.mkdir(parents=True, exist_ok=True)
            created_directories.append(directory_name)

    for file_name in ("plan.json", "plan.md"):
        file_path = root / file_name
        if not file_path.exists():
            default_content = "{}" if file_name.endswith(".json") else "# Plan\n"
            file_path.write_text(default_content, encoding="utf-8")
            created_files.append(file_name)

    for file_name in REQUIRED_FILES:
        file_path = root / file_name
        if not file_path.is_file():
            missing_required_files.append(file_name)
        elif file_name == "config.json" and not file_path.read_text(encoding="utf-8").strip():
            missing_required_files.append("config.json (empty)")

    return ProjectValidationResult(
        project_root=root,
        created_directories=created_directories,
        created_files=created_files,
        missing_required_files=missing_required_files,
        is_valid=not missing_required_files,
    )


def get_raw_videos(project: Project) -> list[Path]:
    """Return raw media files configured for the project."""
    input_config = project.config.input
    if isinstance(input_config, FolderInput):
        media_dir = project.resolve_input_dir()
        if not media_dir.is_dir():
            raise FileNotFoundError(f"raw media folder not found: {media_dir}")
        files = [
            path
            for path in sorted(media_dir.iterdir())
            if path.is_file() and path.suffix.lower() in MEDIA_EXTENSIONS
        ]
        return files

    if isinstance(input_config, PathsInput):
        resolved_paths: list[Path] = []
        for configured_path in input_config.paths:
            candidate = Path(configured_path)
            if not candidate.is_absolute():
                candidate = (project.root / candidate).resolve()
            if not candidate.is_file():
                raise FileNotFoundError(f"configured media file not found: {candidate}")
            if candidate.suffix.lower() not in MEDIA_EXTENSIONS:
                raise ValueError(f"unsupported media extension: {candidate}")
            resolved_paths.append(candidate)
        return resolved_paths

    raise ValueError("unsupported project input configuration")


def save_project(project: Project) -> Path:
    """Persist the project configuration to ``config.json``."""
    config_path = project.config_path
    config_path.write_text(
        json.dumps(project.config.model_dump(mode="json"), indent=2) + "\n",
        encoding="utf-8",
    )
    return config_path
