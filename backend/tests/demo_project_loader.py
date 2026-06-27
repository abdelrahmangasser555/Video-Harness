"""Rich terminal demo for Phase 1 project loader utilities."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from rich import box
from rich.console import Console
from rich.panel import Panel
from rich.progress import Progress, SpinnerColumn, TextColumn
from rich.rule import Rule
from rich.table import Table
from rich.text import Text

from core.media import (
    classify_video_type,
    extract_audio,
    extract_frames,
    get_project,
    get_raw_videos,
    get_video_info,
    merge_videos,
    validate_project,
)
from core.paths import find_repo_root
from tests.sample_data import SAMPLE_PROJECT_CONFIG

console = Console()
PROJECT_RELATIVE_PATH = Path("projects/project_test_001")


def _ensure_project_config(project_root: Path) -> None:
    config_path = project_root / "config.json"
    if not config_path.read_text(encoding="utf-8").strip():
        config_path.write_text(
            json.dumps(SAMPLE_PROJECT_CONFIG, indent=2) + "\n",
            encoding="utf-8",
        )


def _header() -> None:
    console.print()
    console.print(
        Panel.fit(
            Text("VideoOS", style="bold cyan")
            + Text("  |  ", style="dim")
            + Text("Phase 1", style="bold magenta")
            + Text("  |  ", style="dim")
            + Text("Project Loader", style="bold green"),
            border_style="bright_blue",
            padding=(1, 2),
        )
    )
    console.print(
        Panel(
            "Canonical project-loading and media utilities for declarative VideoOS projects.\n"
            "All generated artifacts are written to the project's [bold]out/[/bold] directory.",
            title="Category",
            border_style="cyan",
        )
    )


def _step(title: str, detail: str) -> None:
    console.print()
    console.print(Rule(title, style="bold blue"))
    console.print(detail, style="dim")


def _show_project_summary(project) -> None:
    table = Table(title="Project Summary", box=box.ROUNDED, show_header=True)
    table.add_column("Field", style="cyan")
    table.add_column("Value", style="white")
    table.add_row("Name", project.name)
    table.add_row("Root", str(project.root))
    table.add_row("Style", project.config.style)
    table.add_row("Orientation", project.config.orientation)
    table.add_row("Resolution", project.config.resolution)
    table.add_row("FPS", str(project.config.fps))
    table.add_row("Input Mode", project.config.input.mode)
    console.print(table)


def _show_video_table(videos: list[Path]) -> None:
    table = Table(title="Raw Videos", box=box.SIMPLE_HEAVY)
    table.add_column("#", justify="right", style="dim")
    table.add_column("File")
    table.add_column("Size", justify="right")
    for index, video in enumerate(videos, start=1):
        size_mb = video.stat().st_size / (1024 * 1024)
        table.add_row(str(index), video.name, f"{size_mb:.2f} MB")
    console.print(table)


def _show_video_info(info) -> None:
    table = Table(title="Video Metadata", box=box.MINIMAL_DOUBLE_HEAD)
    table.add_column("Property", style="cyan")
    table.add_column("Value")
    table.add_row("Duration", f"{info.duration:.2f}s")
    table.add_row("FPS", f"{info.fps:.2f}")
    table.add_row("Codec", info.codec)
    table.add_row("Resolution", info.resolution)
    table.add_row("Audio Channels", str(info.audio_channels or "none"))
    table.add_row("Bitrate", str(info.bitrate or "unknown"))
    table.add_row("Format", info.format)
    console.print(table)


def main() -> int:
    repo_root = find_repo_root()
    project_root = (repo_root / PROJECT_RELATIVE_PATH).resolve()

    _header()
    console.print(f"Repository: [bold]{repo_root}[/bold]")
    console.print(f"Project:    [bold]{project_root}[/bold]")

    if not project_root.exists():
        console.print("[bold red]Project directory was not found.[/bold red]")
        return 1

    _ensure_project_config(project_root)

    with Progress(
        SpinnerColumn(),
        TextColumn("[progress.description]{task.description}"),
        console=console,
        transient=True,
    ) as progress:
        progress.add_task("Validating project layout...", total=None)
        validation = validate_project(project_root)

    if validation.created_directories:
        console.print(
            f"[green]Created directories:[/green] {', '.join(validation.created_directories)}"
        )
    if validation.created_files:
        console.print(f"[green]Created files:[/green] {', '.join(validation.created_files)}")

    if not validation.is_valid:
        console.print(
            Panel(
                "\n".join(validation.missing_required_files),
                title="Missing Required Files",
                border_style="red",
            )
        )
        return 1

    _step("Load Project", "Reading config.json and building the Project model.")
    project = get_project(project_root)
    _show_project_summary(project)

    _step("Discover Raw Media", "Resolving configured raw video paths.")
    videos = get_raw_videos(project)
    _show_video_table(videos)

    first_video = videos[0]
    _step("Inspect Metadata", f"Running ffprobe on {first_video.name}.")
    info = get_video_info(first_video)
    _show_video_info(info)

    _step("Classify Video", "Applying lightweight heuristics to the first raw video.")
    classification = classify_video_type(first_video)
    console.print(
        Panel(
            classification.replace("_", " ").title(),
            title="Detected Type",
            border_style="magenta",
        )
    )

    _step("Extract Audio", "Writing out/extracted_audio.wav")
    audio_path = extract_audio(project, source_path=first_video)
    console.print(f"[green]OK[/green]  {audio_path}")

    _step("Extract Frames", "Writing out/frames/ every 2 seconds")
    frames_dir = extract_frames(project, interval_seconds=2.0, source_path=first_video)
    frame_count = len(list(frames_dir.glob("frame_*.jpg")))
    console.print(f"[green]OK[/green]  {frames_dir} ({frame_count} frames)")

    _step("Merge Videos", "Concatenating raw videos into out/assembled.mp4")
    assembled_path = merge_videos(project)
    assembled_info = get_video_info(assembled_path)
    console.print(f"[green]OK[/green]  {assembled_path}")
    console.print(
        f"Assembled duration: [bold]{assembled_info.duration:.2f}s[/bold] | "
        f"Resolution: [bold]{assembled_info.resolution}[/bold]"
    )

    console.print()
    console.print(
        Panel(
            "\n".join(
                [
                    f"{audio_path.relative_to(project.root)}",
                    f"{frames_dir.relative_to(project.root)}/",
                    f"{assembled_path.relative_to(project.root)}",
                ]
            ),
            title="Generated Artifacts",
            border_style="green",
        )
    )
    console.print("[bold green]Project loader demo completed successfully.[/bold green]")
    console.print()
    return 0


if __name__ == "__main__":
    sys.exit(main())
