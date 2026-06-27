"""Phase 3 editing pipeline utilities."""

from core.editing.decisions import build_edit_decisions
from core.editing.fillers import detect_fillers
from core.editing.pauses import detect_pauses, detect_transcript_gaps, merge_pause_regions
from core.editing.persist import save_edit_decisions
from core.editing.pipeline import clean_video
from core.editing.trim import apply_edits, trim_video_segments

__all__ = [
    "apply_edits",
    "build_edit_decisions",
    "clean_video",
    "detect_fillers",
    "detect_pauses",
    "detect_transcript_gaps",
    "merge_pause_regions",
    "save_edit_decisions",
    "trim_video_segments",
]
