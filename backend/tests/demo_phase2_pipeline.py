"""Rich terminal demo for Phase 2 assembly and transcript pipeline."""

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
from core.media.project_loader import get_project
from core.paths import find_repo_root, prepare_huggingface_cache

prepare_huggingface_cache()
from core.transcript import (
    detect_scene_segments,
    generate_srt,
    generate_word_timestamps,
    save_transcript,
    transcribe_video,
)

console = Console()


def main() -> int:
    repo_root = find_repo_root()
    project_path = repo_root / "projects" / "project_test_001"
    project = get_project(project_path)

    console.print(Panel.fit("[bold cyan]VideoOS[/] Phase 2 — Assembly & Transcript", border_style="blue"))
    console.print(Rule("Compose Base Video"))
    assembled = compose_base_video(project)
    console.print(f"[green]OK[/] {assembled}")

    console.print(Rule("Transcribe"))
    transcript = transcribe_video(project, language=None)
    console.print(f"[green]OK[/] language={transcript.language}, segments={len(transcript.segments)}")

    console.print(Rule("Export Artifacts"))
    srt_path = generate_srt(transcript, project)
    words_path = generate_word_timestamps(transcript, project)
    saved = save_transcript(transcript, project)
    segments = detect_scene_segments(project)

    table = Table(title="Phase 2 Outputs")
    table.add_column("Artifact")
    table.add_column("Detail")
    table.add_row(str(assembled.name), f"{assembled.stat().st_size // 1024} KB")
    table.add_row(str(srt_path.name), f"{len(transcript.segments)} cues")
    table.add_row(str(words_path.name), f"{len(transcript.words)} words")
    table.add_row("scene_segments.json", f"{len(segments)} segments")
    for label, path in saved.items():
        table.add_row(path.name, label)
    console.print(table)

    structure_path = project.out_dir / "video_structure.json"
    if structure_path.is_file():
        structure = json.loads(structure_path.read_text(encoding="utf-8"))
        console.print(Panel(str(structure.get("clips", [])), title="video_structure.json", border_style="cyan"))

    console.print("[bold green]Phase 2 pipeline completed.[/]")
    return 0


if __name__ == "__main__":
    sys.exit(main())
