"""Unicode-safe NFC normalization, spoofing detection, turn ordering, and coverage status."""

from __future__ import annotations

import re
import unicodedata
from dataclasses import dataclass
from typing import Any

from sentinel.shared.enums import CoverageStatus

SUPPORTED_LANGUAGES = {"en", "en-in", "hi", "te", "ta", "bn", "mr", "kn"}

_RE_C0_C1 = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f-\x9f]")
_RE_BIDI = re.compile(r"[\u202a-\u202e\u2066-\u2069]")
_RE_SUSPICIOUS_ZW = re.compile(r"(?:[\u200b\ufeff]|(?<=[A-Za-z0-9])[\u200c\u200d](?=[A-Za-z0-9]))")


@dataclass(frozen=True, slots=True)
class NormalizedTextResult:
    normalized_text: str
    formatting_flags: list[str]


def normalize_turn_content(raw_text: str) -> NormalizedTextResult:
    """Normalize text to Unicode NFC while stripping spoofing control/bidi characters cleanly."""
    flags: list[str] = []
    cleaned = raw_text

    if _RE_C0_C1.search(cleaned):
        flags.append("CONTROL_CHARS_STRIPPED")
        cleaned = _RE_C0_C1.sub(" ", cleaned)

    if _RE_BIDI.search(cleaned):
        flags.append("BIDI_OVERRIDE_STRIPPED")
        cleaned = _RE_BIDI.sub("", cleaned)

    # Preserve valid Indic/Arabic ZWJ/ZWNJ, flag & strip suspicious mid-ASCII zero-width spoofing
    if _RE_SUSPICIOUS_ZW.search(cleaned):
        flags.append("ZERO_WIDTH_SPOOFING")
        cleaned = _RE_SUSPICIOUS_ZW.sub("", cleaned)

    # Collapse ASCII tabs to single space while preserving line structure cleanly
    cleaned = cleaned.replace("\t", " ")
    nfc_text = unicodedata.normalize("NFC", cleaned)
    return NormalizedTextResult(normalized_text=nfc_text, formatting_flags=flags)


def sort_turns_canonical(turns: list[dict[str, Any]]) -> list[dict[str, Any]]:
    """Order turns deterministically by sequence_number and timestamp."""
    return sorted(
        turns,
        key=lambda t: (
            int(t["sequence_number"]),
            str(t.get("timestamp") or ""),
            str(t.get("external_turn_id") or ""),
        ),
    )


def classify_call_coverage(
    *,
    language: str | None,
    turns: list[dict[str, Any]],
    actions_count: int,
    metadata: dict[str, Any],
) -> tuple[str, list[str]]:
    """Classify call-level coverage_status and structural coverage_flags."""
    flags: list[str] = []

    if language:
        norm_lang = language.strip().lower()
        base_lang = norm_lang.split("-")[0]
        if norm_lang not in SUPPORTED_LANGUAGES and base_lang not in SUPPORTED_LANGUAGES:
            flags.append(f"UNSUPPORTED_LANGUAGE:{language}")
            return CoverageStatus.UNSUPPORTED_LANGUAGE.value, flags

    if not turns:
        flags.append("EMPTY_TRANSCRIPT")
        return CoverageStatus.TRANSCRIPT_INCOMPLETE.value, flags

    seqs = [int(t["sequence_number"]) for t in turns]
    sorted_seqs = sorted(seqs)
    if sorted_seqs != list(range(1, len(sorted_seqs) + 1)):
        flags.append("TURN_SEQUENCE_GAP")

    speakers = {str(t.get("speaker") or t.get("speaker_role", "UNKNOWN")) for t in turns}
    if "UNKNOWN" in speakers:
        flags.append("SPEAKER_ROLE_UNKNOWN")
    if "AGENT" not in speakers:
        flags.append("MISSING_AGENT_TURNS")

    if "TURN_SEQUENCE_GAP" in flags or "MISSING_AGENT_TURNS" in flags:
        return CoverageStatus.TRANSCRIPT_INCOMPLETE.value, flags

    if metadata.get("actions_unavailable") is True or (
        actions_count == 0 and metadata.get("tools_expected") is True
    ):
        flags.append("ACTIONS_MISSING_OR_UNAVAILABLE")
        return CoverageStatus.ACTIONS_UNAVAILABLE.value, flags

    return CoverageStatus.COMPLETE.value, flags
