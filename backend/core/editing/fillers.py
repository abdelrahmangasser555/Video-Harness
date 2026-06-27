"""Filler word detection from transcript artifacts."""

from __future__ import annotations

import json
import re
import unicodedata
from pathlib import Path

from core.models.editing import EditingConfig, FillerWord
from core.models.transcript import Transcript, WordTimestamp
from core.transcript.language import contains_arabic_script

ENGLISH_FILLERS = frozenset(
    {
        "uh",
        "um",
        "umm",
        "ah",
        "eh",
        "er",
        "like",
        "basically",
        "literally",
        "actually",
    }
)
ENGLISH_PHRASE_FILLERS = (
    "you know",
    "sort of",
    "kind of",
)
ARABIC_FILLERS = frozenset(
    {
        "يعني",
        "اممم",
        "امم",
        "اه",
        "اهه",
        "طيب",
        "مم",
        "اها",
    }
)
_WORD_SPLIT_RE = re.compile(r"[^\w\u0600-\u06FF]+", re.UNICODE)


def detect_fillers(
    transcript: Transcript | dict | Path | str,
    settings: EditingConfig | None = None,
) -> list[FillerWord]:
    """Detect filler words from ``transcript.json`` word timings."""
    _ = settings or EditingConfig()
    loaded = _load_transcript(transcript)
    fillers: list[FillerWord] = []
    words = _collect_words(loaded)

    index = 0
    while index < len(words):
        current = words[index]
        normalized = _normalize_word(current.word)
        if not normalized:
            index += 1
            continue

        phrase_match = _match_phrase_filler(words, index)
        if phrase_match is not None:
            fillers.append(phrase_match)
            index += phrase_match.word.count(" ") + 1
            continue

        language = _word_language(current.word)
        if _is_filler_token(normalized, language):
            fillers.append(
                FillerWord(
                    word=current.word.strip(),
                    start=current.start,
                    end=current.end,
                    language=language,
                )
            )
        index += 1

    return fillers


def _load_transcript(transcript: Transcript | dict | Path | str) -> Transcript | dict:
    if isinstance(transcript, Transcript):
        return transcript
    if isinstance(transcript, dict):
        return transcript
    path = Path(transcript)
    payload = json.loads(path.read_text(encoding="utf-8"))
    return payload


def _collect_words(transcript: Transcript | dict) -> list[WordTimestamp]:
    if isinstance(transcript, Transcript):
        if transcript.words:
            return list(transcript.words)
        words: list[WordTimestamp] = []
        for segment in transcript.segments:
            words.extend(segment.words)
        return words

    words_payload = transcript.get("words")
    if isinstance(words_payload, list) and words_payload:
        return [WordTimestamp.model_validate(item) for item in words_payload]

    collected: list[WordTimestamp] = []
    for segment in transcript.get("segments", []):
        for item in segment.get("words", []):
            collected.append(WordTimestamp.model_validate(item))
    return collected


def _match_phrase_filler(words: list[WordTimestamp], start_index: int) -> FillerWord | None:
    if start_index >= len(words):
        return None

    for phrase in ENGLISH_PHRASE_FILLERS:
        phrase_tokens = phrase.split()
        end_index = start_index + len(phrase_tokens)
        if end_index > len(words):
            continue
        candidate = " ".join(_normalize_word(words[i].word) for i in range(start_index, end_index))
        if candidate == phrase:
            return FillerWord(
                word=" ".join(words[i].word.strip() for i in range(start_index, end_index)),
                start=words[start_index].start,
                end=words[end_index - 1].end,
                language="en",
            )
    return None


def _normalize_word(word: str) -> str:
    normalized = unicodedata.normalize("NFKC", word).strip().lower()
    normalized = _WORD_SPLIT_RE.sub("", normalized)
    return normalized


def _word_language(word: str) -> str:
    if contains_arabic_script(word):
        return "ar"
    if re.search(r"[a-z]", word.lower()):
        return "en"
    return "unknown"


def _is_filler_token(token: str, language: str) -> bool:
    if language == "ar":
        return token in ARABIC_FILLERS
    if language == "en":
        return token in ENGLISH_FILLERS
    return token in ENGLISH_FILLERS or token in ARABIC_FILLERS
