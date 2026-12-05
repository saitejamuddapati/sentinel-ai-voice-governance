"""Deterministic severity & honest UNCALIBRATED ordinal confidence band scoring."""

from __future__ import annotations

from sentinel.modules.deterministic_evaluation.service import FindingDraft
from sentinel.shared.enums import ConfidenceBand, Severity

_SEVERITY_RANK = {
    Severity.CRITICAL.value: 4,
    Severity.HIGH.value: 3,
    Severity.MEDIUM.value: 2,
    Severity.LOW.value: 1,
    Severity.NONE.value: 0,
}


def classify_overall_risk(
    *,
    assessment_verdict: str,
    findings: list[FindingDraft],
    has_uncertain: bool,
) -> tuple[str, str]:
    """Compute (overall_severity, confidence_band) using ordinal UNCALIBRATED bands only."""
    if findings:
        top_sev = max(
            (f.severity for f in findings),
            key=lambda s: _SEVERITY_RANK.get(s, 0),
        )
        # Highest confidence if deterministic evidence backed CRITICAL/HIGH finding
        det_present = any(f.detector_type == "DETERMINISTIC" for f in findings)
        band = ConfidenceBand.HIGH.value if det_present else ConfidenceBand.MEDIUM.value
        return top_sev, band

    if assessment_verdict == "UNCERTAIN" or has_uncertain:
        return Severity.MEDIUM.value, ConfidenceBand.UNCERTAIN.value

    if assessment_verdict == "NOT_EVALUATED":
        return Severity.NONE.value, ConfidenceBand.UNCERTAIN.value

    return Severity.NONE.value, ConfidenceBand.HIGH.value
