"""Environment validation entrypoint for VideoOS backend dependencies."""

from __future__ import annotations

import os
import re
import shutil
import subprocess
import sys
from collections.abc import Callable
from dataclasses import dataclass
from importlib.metadata import PackageNotFoundError, version as package_version
from pathlib import Path

from rich.console import Console

LABEL_WIDTH = 18
ERROR_MAX_LENGTH = 96


@dataclass(frozen=True)
class EnvironmentCheck:
    label: str
    package_name: str | None
    validate: Callable[[], str | None]


@dataclass(frozen=True)
class CheckResult:
    label: str
    ok: bool
    version: str | None = None
    error: str | None = None


def _lookup_version(package_name: str | None) -> str | None:
    if package_name is None:
        return None
    try:
        return package_version(package_name)
    except PackageNotFoundError:
        return None


def _short_error(message: str, max_length: int = ERROR_MAX_LENGTH) -> str:
    single_line = " ".join(message.split())
    if len(single_line) <= max_length:
        return single_line
    return f"{single_line[: max_length - 3]}..."


def _prepare_native_library_paths() -> None:
    """Expose FFmpeg and torchcodec DLL directories on Windows."""
    if not sys.platform.startswith("win"):
        return

    candidate_dirs: list[Path] = []

    configured = os.environ.get("VIDEOOS_FFMPEG_SHARED_BIN")
    if configured:
        candidate_dirs.append(Path(configured))

    backend_root = Path(__file__).resolve().parent
    for shared_root in backend_root.glob(".ffmpeg-shared/extracted/*/bin"):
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


def _validate_pydantic() -> str | None:
    from pydantic import BaseModel

    class SampleModel(BaseModel):
        value: int

    assert SampleModel(value=42).value == 42
    return None


def _validate_opencv() -> str | None:
    import cv2
    import numpy as np

    image = np.zeros((8, 8, 3), dtype=np.uint8)
    resized = cv2.resize(image, (4, 4))
    assert resized.shape == (4, 4, 3)
    return getattr(cv2, "__version__", None)


def _validate_pillow() -> str | None:
    from PIL import Image

    image = Image.new("RGB", (2, 2), color=(10, 20, 30))
    assert image.size == (2, 2)
    return getattr(Image, "__version__", None)


def _validate_whisperx() -> str | None:
    from core.paths import prepare_huggingface_cache

    prepare_huggingface_cache()
    import whisperx

    assert hasattr(whisperx, "load_model") or hasattr(whisperx, "load_audio")
    return getattr(whisperx, "__version__", None)


def _validate_gemini() -> str | None:
    from google import genai

    assert hasattr(genai, "Client")
    return None


def _validate_ffmpeg() -> str | None:
    ffmpeg = shutil.which("ffmpeg")
    if ffmpeg is None:
        raise RuntimeError("ffmpeg not found on PATH")

    completed = subprocess.run(
        [ffmpeg, "-version"],
        capture_output=True,
        text=True,
        timeout=15,
        check=False,
    )
    if completed.returncode != 0:
        raise RuntimeError(f"ffmpeg -version exited with code {completed.returncode}")

    output = completed.stdout or completed.stderr
    match = re.search(r"ffmpeg version (\S+)", output)
    return match.group(1) if match else None


def _validate_rich() -> str | None:
    from rich.console import Console

    Console(force_terminal=False, quiet=True)
    return None


def _validate_typer() -> str | None:
    import typer

    app = typer.Typer()
    assert app.info is not None
    return getattr(typer, "__version__", None)


def _validate_sentence_transformers() -> str | None:
    _prepare_native_library_paths()
    import sentence_transformers
    from sentence_transformers import SentenceTransformer

    assert sentence_transformers is not None
    assert SentenceTransformer is not None
    return getattr(sentence_transformers, "__version__", None)


def _validate_qdrant() -> str | None:
    from qdrant_client import QdrantClient

    assert QdrantClient is not None
    return None


def _validate_numpy() -> str | None:
    import numpy as np

    assert np.array([1, 2, 3]).sum() == 6
    return np.__version__


def _validate_pytest() -> str | None:
    import pytest

    assert callable(pytest.main)
    return getattr(pytest, "__version__", None)


def get_environment_checks() -> list[EnvironmentCheck]:
    return [
        EnvironmentCheck("Pydantic", "pydantic", _validate_pydantic),
        EnvironmentCheck("OpenCV", "opencv-python", _validate_opencv),
        EnvironmentCheck("Pillow", "pillow", _validate_pillow),
        EnvironmentCheck("WhisperX", "whisperx", _validate_whisperx),
        EnvironmentCheck("Gemini SDK", "google-genai", _validate_gemini),
        EnvironmentCheck("FFmpeg", None, _validate_ffmpeg),
        EnvironmentCheck("Rich", "rich", _validate_rich),
        EnvironmentCheck("Typer", "typer", _validate_typer),
        EnvironmentCheck(
            "SentenceTransformers",
            "sentence-transformers",
            _validate_sentence_transformers,
        ),
        EnvironmentCheck("Qdrant", "qdrant-client", _validate_qdrant),
        EnvironmentCheck("NumPy", "numpy", _validate_numpy),
        EnvironmentCheck("Pytest", "pytest", _validate_pytest),
    ]


def run_check(check: EnvironmentCheck) -> CheckResult:
    try:
        version_override = check.validate()
        resolved_version = version_override or _lookup_version(check.package_name)
        return CheckResult(label=check.label, ok=True, version=resolved_version)
    except Exception as exc:  # noqa: BLE001 — collect every failure for the report
        return CheckResult(label=check.label, ok=False, error=_short_error(str(exc)))


def validate_environment() -> list[CheckResult]:
    _prepare_native_library_paths()
    return [run_check(check) for check in get_environment_checks()]


def environment_is_healthy(results: list[CheckResult] | None = None) -> bool:
    checks = results if results is not None else validate_environment()
    return all(check.ok for check in checks)


def format_check_line(result: CheckResult, label_width: int = LABEL_WIDTH) -> str:
    dots = "." * max(1, label_width - len(result.label))
    if result.ok:
        if result.version:
            return f"{result.label} {dots} OK ({result.version})"
        return f"{result.label} {dots} OK"
    return f"{result.label} {dots} FAIL ({result.error})"


def print_environment_report(console: Console | None = None) -> bool:
    console = console or Console()
    results = validate_environment()
    healthy = environment_is_healthy(results)

    for result in results:
        line = format_check_line(result)
        if result.ok:
            console.print(line)
        else:
            console.print(line, style="red")

    console.print()
    if healthy:
        console.print("Environment healthy.")
    else:
        console.print(
            "Environment unhealthy - one or more checks failed.",
            style="bold red",
        )

    return healthy


def main() -> int:
    return 0 if print_environment_report() else 1


if __name__ == "__main__":
    sys.exit(main())
