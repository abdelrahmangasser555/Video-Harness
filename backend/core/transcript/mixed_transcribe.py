"""Per-chunk transcription for Arabic/English code-switching."""

from __future__ import annotations

from dataclasses import replace
from typing import TYPE_CHECKING

import numpy as np

from whisperx.audio import SAMPLE_RATE
from whisperx.vads import Pyannote, Vad

if TYPE_CHECKING:
    from whisperx.asr import FasterWhisperPipeline

    from core.transcript.language import TranscriptionSettings


def transcribe_mixed_language(
    pipeline: FasterWhisperPipeline,
    audio: np.ndarray,
    *,
    settings: TranscriptionSettings,
    batch_size: int = 8,
    chunk_size: float = 12.0,
) -> dict:
    """Transcribe audio with language detection on each VAD chunk.

    WhisperX defaults to detecting language once on the first 30 seconds, which
    forces Arabic decoding over entire clips and transliterates embedded English
    terms. This path re-detects language per speech chunk instead.
    """
    vad_segments = _collect_vad_segments(pipeline, audio, chunk_size=chunk_size)
    if not vad_segments:
        return {"segments": [], "language": settings.primary_language or "ar"}

    options = pipeline.options
    if settings.mode == "mixed":
        options = replace(
            options,
            condition_on_previous_text=False,
            initial_prompt=None,
            hotwords=" ".join(settings.hotwords) if settings.hotwords else options.hotwords,
        )

    segments: list[dict] = []
    detected_languages: list[str] = []

    for vad_segment in vad_segments:
        start = float(vad_segment["start"])
        end = float(vad_segment["end"])
        slice_start = int(start * SAMPLE_RATE)
        slice_end = int(end * SAMPLE_RATE)
        slice_audio = audio[slice_start:slice_end]
        if slice_audio.size == 0:
            continue

        if slice_audio.shape[0] < 3 * SAMPLE_RATE:
            text, chunk_language = _transcribe_chunk_fixed(
                pipeline,
                slice_audio,
                language=settings.primary_language or "ar",
                options=options,
            )
        else:
            text, chunk_language = _transcribe_chunk_multilingual(
                pipeline,
                slice_audio,
                options=options,
                fallback_language=settings.primary_language or "ar",
            )
        detected_languages.append(chunk_language)

        segments.append(
            {
                "text": text,
                "start": round(start, 3),
                "end": round(end, 3),
                "language": chunk_language,
            }
        )

    overall_language = _dominant_language(
        detected_languages,
        fallback=settings.primary_language or "ar",
    )
    return {"segments": segments, "language": overall_language}


def _collect_vad_segments(
    pipeline: FasterWhisperPipeline,
    audio: np.ndarray,
    *,
    chunk_size: float,
) -> list[dict]:
    if issubclass(type(pipeline.vad_model), Vad):
        waveform = pipeline.vad_model.preprocess_audio(audio)
        merge_chunks = pipeline.vad_model.merge_chunks
    else:
        waveform = Pyannote.preprocess_audio(audio)
        merge_chunks = Pyannote.merge_chunks

    vad_segments = pipeline.vad_model(
        {"waveform": waveform, "sample_rate": SAMPLE_RATE},
    )
    return merge_chunks(
        vad_segments,
        chunk_size,
        onset=pipeline._vad_params["vad_onset"],
        offset=pipeline._vad_params["vad_offset"],
    )


def _dominant_language(languages: list[str], *, fallback: str) -> str:
    if not languages:
        return fallback
    counts: dict[str, int] = {}
    for language in languages:
        counts[language] = counts.get(language, 0) + 1
    return max(counts, key=counts.get)


def _transcribe_chunk_multilingual(
    pipeline: FasterWhisperPipeline,
    audio: np.ndarray,
    *,
    options,
    fallback_language: str,
) -> tuple[str, str]:
    segments, info = pipeline.model.transcribe(
        audio,
        language=None,
        multilingual=True,
        language_detection_threshold=0.65,
        beam_size=options.beam_size,
        best_of=options.best_of,
        patience=options.patience,
        compression_ratio_threshold=options.compression_ratio_threshold,
        log_prob_threshold=options.log_prob_threshold,
        no_speech_threshold=options.no_speech_threshold,
        condition_on_previous_text=options.condition_on_previous_text,
        initial_prompt=options.initial_prompt,
        hotwords=options.hotwords,
        without_timestamps=options.without_timestamps,
        word_timestamps=False,
    )
    text = " ".join(segment.text.strip() for segment in segments).strip()
    language = info.language or fallback_language
    if language == "en" and info.language_probability < 0.55:
        return _transcribe_chunk_fixed(
            pipeline,
            audio,
            language=fallback_language,
            options=options,
        )
    return text, language


def _transcribe_chunk_fixed(
    pipeline: FasterWhisperPipeline,
    audio: np.ndarray,
    *,
    language: str,
    options,
) -> tuple[str, str]:
    segments, _info = pipeline.model.transcribe(
        audio,
        language=language,
        beam_size=options.beam_size,
        best_of=options.best_of,
        patience=options.patience,
        compression_ratio_threshold=options.compression_ratio_threshold,
        log_prob_threshold=options.log_prob_threshold,
        no_speech_threshold=options.no_speech_threshold,
        condition_on_previous_text=options.condition_on_previous_text,
        initial_prompt=options.initial_prompt,
        hotwords=options.hotwords,
        without_timestamps=options.without_timestamps,
        word_timestamps=False,
    )
    text = " ".join(segment.text.strip() for segment in segments).strip()
    return text, language
