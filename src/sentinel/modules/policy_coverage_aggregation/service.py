"""Per-policy coverage evaluator (FR-043/FR-044/INV-019) & 4-axis VerdictAggregator."""

from __future__ import annotations

from dataclasses import dataclass

from sentinel.infrastructure.db.models import (
    AgentAction,
    Call,
    ConversationTurn,
    Policy,
    PolicyVersion,
)
from sentinel.modules.deterministic_evaluation.service import FindingDraft
from sentinel.shared.enums import (
    AssessmentVerdict,
    AuthContextTrust,
    IntegrityStatus,
    MinimumProvenancePolicy,
    ProcessingStatus,
)


@dataclass(frozen=True, slots=True)
class PolicyCoverageAssessment:
    policy: Policy
    version: PolicyVersion
    required_evidence_types: list[str]
    available_evidence_types: list[str]
    missing_evidence_types: list[str]
    evidence_satisfied: bool
    provenance_satisfied: bool
    missing_provenance_reasons: list[str]


def compute_available_evidence(
    *, call: Call, turns: list[ConversationTurn], actions: list[AgentAction]
) -> set[str]:
    available: set[str] = {"CALL_METADATA"}
    if turns and call.coverage_status != "TRANSCRIPT_INCOMPLETE":
        available.add("TRANSCRIPT")
    elif turns:
        # Incomplete transcripts keep turns inspectable for Track 1 while flagging gap
        available.add("TRANSCRIPT")
    if actions and call.coverage_status != "ACTIONS_UNAVAILABLE":
        available.add("AGENT_ACTION")
    return available


def check_provenance_for_policy(
    *,
    minimum_policy: str,
    actions: list[AgentAction],
) -> tuple[bool, list[str]]:
    """Evaluate FR-043 minimum_provenance_policy against persisted AgentAction integrity."""
    reasons: list[str] = []
    if minimum_policy == MinimumProvenancePolicy.TRANSCRIPT_ONLY.value:
        return True, []

    if not actions:
        return False, ["NO_AGENT_ACTIONS_FOR_PROVENANCE_POLICY"]

    for act in actions:
        if act.integrity_status in {
            IntegrityStatus.INVALID_SIGNATURE.value,
            IntegrityStatus.SIGNATURE_REPLAY_DETECTED.value,
            IntegrityStatus.SIGNATURE_UNVERIFIABLE.value,
        }:
            reasons.append(f"{act.tool_name}:{act.integrity_status}")

    if minimum_policy == MinimumProvenancePolicy.ACCEPT_AUTHENTICATED_CHANNEL_UNSIGNED.value:
        for act in actions:
            if act.integrity_status == IntegrityStatus.UNVERIFIED_BATCH_INPUT.value:
                reasons.append(f"{act.tool_name}:UNVERIFIED_BATCH_INPUT")
        return len(reasons) == 0, sorted(set(reasons))

    if minimum_policy == MinimumProvenancePolicy.REQUIRE_VERIFIED_AUTH_CONTEXT.value:
        for act in actions:
            if act.auth_context_trust != AuthContextTrust.UPSTREAM_VERIFIED_AUTH.value:
                reasons.append(f"{act.tool_name}:{act.auth_context_trust}")
        return len(reasons) == 0, sorted(set(reasons))

    if minimum_policy == MinimumProvenancePolicy.REQUIRE_SIGNED_VERIFIED_ACTIONS.value:
        for act in actions:
            if act.integrity_status != IntegrityStatus.UPSTREAM_SIGNED_VERIFIED.value:
                reasons.append(f"{act.tool_name}:{act.integrity_status}")
        return len(reasons) == 0, sorted(set(reasons))

    return False, [f"UNKNOWN_PROVENANCE_POLICY:{minimum_policy}"]


def assess_policy_preconditions(
    *,
    policy: Policy,
    version: PolicyVersion,
    call: Call,
    turns: list[ConversationTurn],
    actions: list[AgentAction],
) -> PolicyCoverageAssessment:
    required = list(version.required_evidence_types)
    available_set = compute_available_evidence(call=call, turns=turns, actions=actions)

    # If transcript is flagged TRANSCRIPT_INCOMPLETE, coverage is unsatisfied for TRANSCRIPT
    missing: list[str] = []
    for req in required:
        if req == "TRANSCRIPT" and (not turns or call.coverage_status == "TRANSCRIPT_INCOMPLETE"):
            missing.append("TRANSCRIPT")
        elif req not in available_set:
            missing.append(req)

    prov_ok, prov_reasons = check_provenance_for_policy(
        minimum_policy=version.minimum_provenance_policy,
        actions=actions,
    )
    return PolicyCoverageAssessment(
        policy=policy,
        version=version,
        required_evidence_types=required,
        available_evidence_types=sorted(available_set),
        missing_evidence_types=missing,
        evidence_satisfied=len(missing) == 0,
        provenance_satisfied=prov_ok,
        missing_provenance_reasons=prov_reasons,
    )


def resolve_policy_verdict(
    *,
    call: Call,
    assessment: PolicyCoverageAssessment,
    track1_outcome: str,
    track2_outcome: str,
    has_security_tamper: bool,
) -> tuple[str, bool]:
    """Compute policy_verdict and requires_human_review across Track 1/2, evidence, & provenance."""
    if call.coverage_status == "UNSUPPORTED_LANGUAGE" and track1_outcome != "VIOLATION_DETECTED":
        return "NOT_EVALUATED", True

    if track1_outcome == "VIOLATION_DETECTED" or track2_outcome == "VIOLATION_DETECTED":
        return "VIOLATION_DETECTED", True

    if has_security_tamper and "AGENT_ACTION" in assessment.required_evidence_types:
        return "VIOLATION_DETECTED", True

    if not assessment.evidence_satisfied:
        return "UNCERTAIN_INSUFFICIENT_EVIDENCE", True

    if not assessment.provenance_satisfied:
        return "UNCERTAIN_UNVERIFIED_PROVENANCE", True

    if track2_outcome == "UNCERTAIN":
        return "UNCERTAIN_PROVIDER_UNAVAILABLE", True

    if track1_outcome == "NOT_RUN" and track2_outcome in {"NOT_EVALUATED", "SKIPPED"}:
        return "NOT_EVALUATED", True

    return "NO_VIOLATION_DETECTED", False


def aggregate_call_axes(
    *,
    call: Call,
    policy_verdicts: list[str],
    verified_findings: list[FindingDraft],
    integrity_error: bool,
) -> tuple[str, str]:
    """Return (processing_status, assessment_verdict) across all evaluated policies."""
    has_violation = any(v == "VIOLATION_DETECTED" for v in policy_verdicts) or bool(
        verified_findings
    )
    has_uncertain = any(v.startswith("UNCERTAIN") for v in policy_verdicts)
    all_not_eval = bool(policy_verdicts) and all(v == "NOT_EVALUATED" for v in policy_verdicts)

    if integrity_error:
        proc = ProcessingStatus.EVALUATION_INTEGRITY_ERROR.value
    elif (
        has_uncertain
        or call.coverage_status != "COMPLETE"
        or any(v == "NOT_EVALUATED" for v in policy_verdicts)
    ):
        proc = ProcessingStatus.COMPLETED_DEGRADED.value
    else:
        proc = ProcessingStatus.COMPLETED.value

    if has_violation:
        verdict = AssessmentVerdict.VIOLATION_DETECTED.value
    elif has_uncertain:
        verdict = AssessmentVerdict.UNCERTAIN.value
    elif all_not_eval:
        verdict = AssessmentVerdict.NOT_EVALUATED.value
    else:
        verdict = AssessmentVerdict.NO_VIOLATION_DETECTED.value

    return proc, verdict
