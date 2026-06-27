"""Run the full VideoOS pipeline: Phase 1 → Phase 2 → Phase 3."""

from __future__ import annotations

import json
import sys
from pathlib import Path

_BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(_BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(_BACKEND_ROOT))

from rich.console import Console
from rich.panel import Panel
from rich.rule import Rule
from rich.table import Table

from core.assembly.compose import compose_base_video
from core.editing import clean_video
from core.media import (
    classify_video_type,
    extract_audio,
    extract_frames,
    get_raw_videos,
    get_video_info,
    validate_project,
)
from core.paths import find_repo_root, prepare_huggingface_cache
from core.transcript import (
    detect_scene_segments,
    generate_srt,
    generate_word_timestamps,
    save_transcript,
    transcribe_video,
)
from tests.test_config import (
    FRAME_EXTRACT_INTERVAL_SECONDS,
    PROJECT_NAME,
    TRANSCRIPT_LANGUAGE,
    editing_config_for_tests,
    load_test_project,
    project_dir,
)

prepare_huggingface_cache()

console = Console()


def run_phase1(project) -> Path:
    console.print(Rule("[bold]Phase 1[/] — Project Loader & Media", style="blue"))
    validation = validate_project(project.root)
    if not validation.is_valid:
        raise RuntimeError("project validation failed")

    videos = get_raw_videos(project)
    console.print(f"Raw videos: {len(videos)}")

    first_video = videos[0]
    info = get_video_info(first_video)
    classification = classify_video_type(first_video)
    console.print(f"Classification: {classification} | duration={info.duration:.1f}s")

    extract_audio(project, source_path=first_video)
    extract_frames(
        project,
        interval_seconds=FRAME_EXTRACT_INTERVAL_SECONDS,
        source_path=first_video,
    )
    assembled = compose_base_video(project)
    console.print(f"[green]OK[/] {assembled.name} ({get_video_info(assembled).duration:.1f}s)")
    return assembled


def run_phase2(project) -> None:
    console.print(Rule("[bold]Phase 2[/] — Assembly & Transcript", style="blue"))
    transcript = transcribe_video(project, language=TRANSCRIPT_LANGUAGE)
    generate_srt(transcript, project)
    generate_word_timestamps(transcript, project)
    save_transcript(transcript, project)
    segments = detect_scene_segments(project)

    console.print(
        f"[green]OK[/] language={transcript.language}, "
        f"segments={len(transcript.segments)}, words={len(transcript.words)}, "
        f"scene_segments={len(segments)}"
    )


def run_phase3(project) -> None:
    console.print(Rule("[bold]Phase 3[/] — Editing", style="blue"))
    result = clean_video(project, settings=editing_config_for_tests())
    console.print(
        f"[green]OK[/] {result.original_duration:.1f}s → {result.final_duration:.1f}s, "
        f"removed={result.removed_segment_count} segments"
    )


def main() -> int:
    repo_root = find_repo_root()
    path = project_dir(repo_root)
    console.print(
        Panel.fit(
            f"[bold cyan]VideoOS[/] Full Pipeline\n[dim]project: {PROJECT_NAME}[/]",
            border_style="blue",
        )
    )
    console.print(f"Repository: {repo_root}")
    console.print(f"Project:    {path}")

    if not path.is_dir():
        console.print(f"[red]Project not found: {path}[/]")
        return 1

    project = load_test_project(repo_root)

    run_phase1(project)
    run_phase2(project)
    run_phase3(project)

    console.print(Rule("Artifacts", style="green"))
    table = Table(title="Project Outputs")
    table.add_column("File")
    table.add_column("Detail")
    artifacts = {
        "assembled.mp4": project.out_dir / "assembled.mp4",
        "edited.mp4": project.out_dir / "edited.mp4",
        "transcript.srt": project.out_dir / "transcript.srt",
        "transcript.json": project.out_dir / "transcript.json",
        "edit_decisions.json": project.out_dir / "edit_decisions.json",
        "editing_report.md": project.out_dir / "editing_report.md",
    }
    for name, file_path in artifacts.items():
        if file_path.is_file():
            if name.endswith(".mp4"):
                detail = f"{get_video_info(file_path).duration:.1f}s"
            else:
                detail = f"{file_path.stat().st_size // 1024} KB"
            table.add_row(name, detail)
    console.print(table)

    report_path = project.out_dir / "editing_report.json"
    if report_path.is_file():
        console.print(
            Panel(
                json.dumps(json.loads(report_path.read_text(encoding="utf-8")), indent=2),
                title="editing_report.json",
            )
        )

    console.print("[bold green]Full pipeline completed.[/]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
