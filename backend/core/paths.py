"""Repository and project path resolution."""

from __future__ import annotations

from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parents[1]


def backend_dir() -> Path:
    """Return the backend package root directory."""
    return _BACKEND_DIR


def find_repo_root(start: Path | None = None) -> Path:
    """Locate the VideoOS repository root (parent of ``backend/`` and ``projects/``)."""
    start = (start or Path.cwd()).resolve()
    for candidate in (start, *start.parents):
        if (candidate / "backend").is_dir() and (candidate / "projects").is_dir():
            return candidate
    return start


def resolve_project_path(project_path: str | Path, repo_root: Path | None = None) -> Path:
    """Resolve a project path to an absolute directory."""
    path = Path(project_path)
    if path.is_absolute():
        return path.resolve()
    root = repo_root or find_repo_root()
    return (root / path).resolve()
