"""WhisperX transcription for assembled project videos."""

from __future__ import annotations

from pathlib import Path

import numpy as np
import torch

from core.media.video import get_video_info
from core.models.project import Project
from core.models.transcript import Transcript, TranscriptSegment, WordTimestamp
from core.paths import prepare_huggingface_cache, prepare_native_library_paths

prepare_huggingface_cache()
import whisperx
from core.transcript.language import (
    normalize_language_code,
    resolve_asr_options,
    resolve_transcription_settings,
    segment_alignment_language,
)
from core.transcript.mixed_transcribe import transcribe_mixed_language


def _transcribe_mixed(model, audio, *, settings, batch_size: int) -> dict:
    return transcribe_mixed_language(
        model,
        audio,
        settings=settings,
        batch_size=batch_size,
        chunk_size=settings.mixed_chunk_seconds,
    )


def transcribe_video(
    project: Project,
    language: str | None = None,
    assembled_name: str = "assembled.mp4",
) -> Transcript:
    """Transcribe ``assembled.mp4`` with WhisperX and return a ``Transcript`` object.

    Language resolution order:
    1. Explicit ``language`` argument
    2. ``config.json`` → ``transcript.language``

    Recommended for Arabic + English code-switching::

        {
          "transcript": {
            "language": "mixed",
            "primary_language": "ar",
            "accuracy": "high",
            "model": "large-v3"
          }
        }

    ``mixed`` keeps Whisper multilingual decoding enabled so English words inside
    Arabic speech are preserved. Alignment uses Arabic or English models per segment.
    """
    prepare_native_library_paths()
    assembled_path = project.out_dir / assembled_name
    if not assembled_path.is_file():
        raise FileNotFoundError(f"assembled video not found: {assembled_path}")

    settings = resolve_transcription_settings(project, language=language)
    device = "cuda" if torch.cuda.is_available() else "cpu"
    compute_type = "float16" if device == "cuda" else "int8"
    video_info = get_video_info(assembled_path)

    audio = whisperx.load_audio(str(assembled_path))
    model = whisperx.load_model(
        settings.model_name,
        device,
        compute_type=compute_type,
        language=None if settings.mode == "mixed" else settings.whisper_language,
        asr_options=resolve_asr_options(settings),
    )

    transcribe_kwargs: dict = {"batch_size": 8}
    if settings.mode == "mixed":
        result = _transcribe_mixed(model, audio, settings=settings, batch_size=8)
    else:
        if settings.whisper_language is not None:
            transcribe_kwargs["language"] = settings.whisper_language
        result = model.transcribe(audio, **transcribe_kwargs)
    detected_language = normalize_language_code(
        str(result.get("language") or settings.whisper_language or settings.primary_language or "unknown")
    )

    aligned = _align_segments(
        result.get("segments", []),
        audio,
        device=device,
        settings=settings,
        detected_language=detected_language,
    )

    segments, words = _build_transcript_segments(aligned)
    return Transcript(
        language=detected_language,
        language_probability=_extract_language_probability(result),
        segments=segments,
        words=words,
        source_video=assembled_path.resolve(),
        duration=video_info.duration,
        mode=settings.mode,
        configured_language=settings.configured_language,
    )


def _align_segments(
    segments: list[dict],
    audio: np.ndarray,
    *,
    device: str,
    settings,
    detected_language: str,
) -> list[dict]:
    if not segments:
        return []

    if settings.mode == "mixed" or (
        settings.mode == "auto" and settings.primary_language in {"ar", "en"}
    ):
        return _align_segments_multilingual(
            segments,
            audio,
            device=device,
            primary_language=settings.primary_language or detected_language,
        )

    alignment_language = detected_language
    if settings.mode == "fixed" and settings.whisper_language is not None:
        alignment_language = normalize_language_code(settings.whisper_language)
    elif settings.primary_language is not None:
        alignment_language = normalize_language_code(settings.primary_language)

    align_model, metadata = whisperx.load_align_model(
        language_code=alignment_language,
        device=device,
    )
    aligned = whisperx.align(
        segments,
        align_model,
        metadata,
        audio,
        device,
        return_char_alignments=False,
    )
    return aligned.get("segments", segments)


def _align_segments_multilingual(
    segments: list[dict],
    audio: np.ndarray,
    *,
    device: str,
    primary_language: str,
) -> list[dict]:
    grouped: dict[str, list[tuple[int, dict]]] = {}

    for index, segment in enumerate(segments):
        alignment_language = normalize_language_code(segment.get("language"))
        if alignment_language == "unknown":
            alignment_language = segment_alignment_language(
                str(segment.get("text", "")),
                primary_language=primary_language,
            )
        grouped.setdefault(alignment_language, []).append((index, segment))

    aligned_by_index: dict[int, dict] = {}
    for alignment_language, indexed_segments in grouped.items():
        if not indexed_segments:
            continue

        indices, batch = zip(*indexed_segments)
        align_model, metadata = whisperx.load_align_model(
            language_code=alignment_language,
            device=device,
        )
        aligned = whisperx.align(
            list(batch),
            align_model,
            metadata,
            audio,
            device,
            return_char_alignments=False,
        )
        for index, aligned_segment in zip(indices, aligned.get("segments", [])):
            aligned_by_index[index] = aligned_segment

    return [aligned_by_index[index] for index in range(len(segments))]


def generate_word_timestamps(
    transcript: Transcript,
    project: Project,
    output_name: str = "words.json",
) -> Path:
    """Write word-level timestamps to ``out/words.json``."""
    import json

    output_path = project.out_dir / output_name
    project.out_dir.mkdir(parents=True, exist_ok=True)
    payload = [word.model_dump(mode="json") for word in transcript.words]
    output_path.write_text(
        json.dumps(payload, indent=2, ensure_ascii=False) + "\n",
        encoding="utf-8",
    )
    return output_path


def _build_transcript_segments(
    raw_segments: list[dict],
) -> tuple[list[TranscriptSegment], list[WordTimestamp]]:
    segments: list[TranscriptSegment] = []
    words: list[WordTimestamp] = []

    for index, segment in enumerate(raw_segments):
        segment_words: list[WordTimestamp] = []
        for raw_word in segment.get("words", []):
            word_text = str(raw_word.get("word", "")).strip()
            if not word_text:
                continue
            word = WordTimestamp(
                word=word_text,
                start=float(raw_word.get("start", 0.0)),
                end=float(raw_word.get("end", 0.0)),
            )
            segment_words.append(word)
            words.append(word)

        segments.append(
            TranscriptSegment(
                id=index,
                start=float(segment.get("start", 0.0)),
                end=float(segment.get("end", 0.0)),
                text=str(segment.get("text", "")).strip(),
                words=segment_words,
            )
        )

    return segments, words


def _extract_language_probability(result: dict) -> float | None:
    language_probability = result.get("language_probability")
    if language_probability is None:
        return None
    return float(language_probability)
