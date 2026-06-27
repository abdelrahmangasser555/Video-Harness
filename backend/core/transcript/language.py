"""Transcription language resolution and text helpers."""

from __future__ import annotations

import os
import re
from dataclasses import dataclass
from typing import Literal

from core.models.project import Project, TranscriptConfig

WhisperLanguage = str | None
TranscriptMode = Literal["auto", "fixed", "mixed"]
TranscriptAccuracy = Literal["standard", "high"]

SUPPORTED_LANGUAGES = frozenset({"ar", "en"})
ARABIC_LANGUAGE_CODES = frozenset({"ar", "arb", "ara"})
ENGLISH_LANGUAGE_CODES = frozenset({"en", "eng"})
ARABIC_SCRIPT_RE = re.compile(r"[\u0600-\u06FF\u0750-\u077F\u08A0-\u08FF]")
LATIN_SCRIPT_RE = re.compile(r"[A-Za-z]")

DEFAULT_WHISPER_MODEL = os.environ.get("VIDEOOS_WHISPER_MODEL", "medium")
DEFAULT_MIXED_CHUNK_SECONDS = 12.0


@dataclass(frozen=True)
class TranscriptionSettings:
    """Resolved WhisperX transcription settings."""

    whisper_language: WhisperLanguage
    mode: TranscriptMode
    configured_language: str
    primary_language: str | None = None
    model_name: str = DEFAULT_WHISPER_MODEL
    accuracy: TranscriptAccuracy = "high"
    hotwords: tuple[str, ...] = ()
    mixed_chunk_seconds: float = DEFAULT_MIXED_CHUNK_SECONDS


def resolve_transcription_settings(
    project: Project,
    language: str | None = None,
) -> TranscriptionSettings:
    """Resolve transcription language from explicit input or project config."""
    transcript_config = project.config.transcript or TranscriptConfig()
    selected = (language or transcript_config.language).lower().strip()
    primary_language = transcript_config.primary_language
    model_name = transcript_config.model or DEFAULT_WHISPER_MODEL
    accuracy = transcript_config.accuracy
    hotwords = tuple(transcript_config.hotwords or ())
    mixed_chunk_seconds = transcript_config.mixed_chunk_seconds or DEFAULT_MIXED_CHUNK_SECONDS

    if selected == "auto":
        return TranscriptionSettings(
            whisper_language=None,
            mode="auto",
            configured_language="auto",
            primary_language=primary_language,
            model_name=model_name,
            accuracy=accuracy,
            hotwords=hotwords,
            mixed_chunk_seconds=mixed_chunk_seconds,
        )

    if selected == "mixed":
        return TranscriptionSettings(
            whisper_language=None,
            mode="mixed",
            configured_language="mixed",
            primary_language=primary_language or "ar",
            model_name=model_name,
            accuracy=accuracy,
            hotwords=hotwords,
            mixed_chunk_seconds=mixed_chunk_seconds,
        )

    if selected not in SUPPORTED_LANGUAGES:
        raise ValueError(f"unsupported transcript language: {selected}")

    return TranscriptionSettings(
        whisper_language=selected,
        mode="fixed",
        configured_language=selected,
        primary_language=selected,
        model_name=model_name,
        accuracy=accuracy,
        hotwords=hotwords,
        mixed_chunk_seconds=mixed_chunk_seconds,
    )


def resolve_asr_options(settings: TranscriptionSettings) -> dict:
    """Return Whisper decoding options tuned for accuracy and language mode."""
    if settings.accuracy == "standard":
        return {
            "beam_size": 5,
            "best_of": 5,
            "condition_on_previous_text": False,
        }

    options = {
        "beam_size": 8,
        "best_of": 8,
        "patience": 1.2,
        "condition_on_previous_text": True,
        "compression_ratio_threshold": 2.2,
        "log_prob_threshold": -1.2,
        "no_speech_threshold": 0.5,
    }

    if settings.mode == "mixed":
        options["condition_on_previous_text"] = False
        if settings.hotwords:
            options["hotwords"] = " ".join(settings.hotwords)
    elif settings.mode == "auto" or settings.primary_language == "ar":
        options["condition_on_previous_text"] = True

    return options


def normalize_language_code(language: str | None) -> str:
    """Normalize Whisper language codes to short ISO-style values."""
    if not language:
        return "unknown"
    normalized = language.lower().strip()
    if normalized in ARABIC_LANGUAGE_CODES or normalized.startswith("ar"):
        return "ar"
    if normalized in ENGLISH_LANGUAGE_CODES or normalized.startswith("en"):
        return "en"
    return normalized


def is_arabic_language(language: str | None) -> bool:
    return normalize_language_code(language) == "ar"


def contains_arabic_script(text: str) -> bool:
    """Return True when text includes Arabic script characters."""
    return bool(ARABIC_SCRIPT_RE.search(text))


def contains_latin_script(text: str) -> bool:
    """Return True when text includes Latin letters."""
    return bool(LATIN_SCRIPT_RE.search(text))


def segment_alignment_language(segment_text: str, primary_language: str = "ar") -> str:
    """Choose an alignment model for a transcript segment."""
    has_arabic = contains_arabic_script(segment_text)
    has_latin = contains_latin_script(segment_text)

    if has_arabic and not has_latin:
        return "ar"
    if has_latin and not has_arabic:
        return "en"
    return normalize_language_code(primary_language)


def arabic_initial_prompt() -> str:
    """Example Arabic phrase for documentation and future prompt support."""
    return "مرحبا، هذا تسجيل باللغة العربية مع كلمات إنجليزية."
