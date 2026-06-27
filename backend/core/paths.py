"""Repository and project path resolution."""

from __future__ import annotations

import os
import shutil
import sys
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


def prepare_native_library_paths() -> None:
    """Expose FFmpeg and torchcodec DLL directories on Windows."""
    if not sys.platform.startswith("win"):
        return

    candidate_dirs: list[Path] = []

    configured = os.environ.get("VIDEOOS_FFMPEG_SHARED_BIN")
    if configured:
        candidate_dirs.append(Path(configured))

    for shared_root in backend_dir().glob(".ffmpeg-shared/extracted/*/bin"):
        candidate_dirs.append(shared_root)

    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is not None:
        candidate_dirs.append(Path(ffmpeg).resolve().parent)

    try:
        import torchcodec
    except Exception:
        pass
    else:
        candidate_dirs.append(Path(torchcodec.__file__).resolve().parent)

    seen: set[str] = set()
    for directory in candidate_dirs:
        normalized = str(directory.resolve())
        if not directory.is_dir() or normalized in seen:
            continue
        if not any(directory.glob("avcodec-*.dll")):
            continue
        seen.add(normalized)
        os.add_dll_directory(normalized)


_HUGGINGFACE_CACHE_PREPARED = False


def prepare_huggingface_cache() -> None:
    """Use file copies instead of symlinks for the Hugging Face Hub cache on Windows.

    Without Developer Mode or admin rights, Windows raises ``WinError 1314`` when
    ``huggingface_hub`` tries to symlink cached model files. Forcing copy-based
    caching avoids that failure during Whisper / faster-whisper model downloads.
    """
    global _HUGGINGFACE_CACHE_PREPARED
    if _HUGGINGFACE_CACHE_PREPARED or not sys.platform.startswith("win"):
        return
    _HUGGINGFACE_CACHE_PREPARED = True

    os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")

    try:
        import huggingface_hub.file_download as hub_download
    except ImportError:
        return

    hub_download.are_symlinks_supported = lambda cache_dir=None: False  # noqa: ARG005

    original_create_symlink = hub_download._create_symlink

    def _create_symlink_with_copy_fallback(src: str, dst: str, new_blob: bool = False) -> None:
        try:
            original_create_symlink(src, dst, new_blob=new_blob)
        except OSError:
            abs_src = os.path.abspath(os.path.expanduser(src))
            abs_dst = os.path.abspath(os.path.expanduser(dst))
            try:
                os.remove(abs_dst)
            except OSError:
                pass
            if new_blob:
                shutil.move(abs_src, abs_dst, copy_function=hub_download._copy_no_matter_what)
            else:
                shutil.copyfile(abs_src, abs_dst)

    hub_download._create_symlink = _create_symlink_with_copy_fallback
