"""Backend EvidenceVerifier validating UTTERANCE_SPAN, ACTION_RECORD, & COVERAGE_CHECK."""

from __future__ import annotations

import uuid
from dataclasses import dataclass

from sentinel.infrastructure.db.models import AgentAction, Call, ConversationTurn
from sentinel.modules.deterministic_evaluation.service import EvidenceDraft, FindingDraft
from sentinel.shared.enums import EvidenceKind


@dataclass(frozen=True, slots=True)
class VerifiedFindingsResult:
    verified_findings: list[FindingDraft]
    rejected_policy_codes: set[str]


def verify_finding_drafts(
    *,
    call: Call,
    turns: list[ConversationTurn],
    actions: list[AgentAction],
    drafts: list[FindingDraft],
) -> VerifiedFindingsResult:
    """Verify every citation against redacted DB records; reject hallucinated citations."""
    turn_by_id: dict[uuid.UUID, ConversationTurn] = {t.turn_id: t for t in turns}
    action_by_id: dict[uuid.UUID, AgentAction] = {a.action_id: a for a in actions}
    total_turns = len(turns)

    verified: list[FindingDraft] = []
    rejected_policies: set[str] = set()

    for draft in drafts:
        verified_evs: list[EvidenceDraft] = []
        valid_finding = bool(draft.evidence)

        for ev in draft.evidence:
            if ev.evidence_type == EvidenceKind.UTTERANCE_SPAN.value:
                if ev.turn_id is None or ev.redacted_excerpt is None:
                    valid_finding = False
                    break
                turn = turn_by_id.get(ev.turn_id)
                if turn is None:
                    valid_finding = False
                    break
                idx = turn.redacted_content.find(ev.redacted_excerpt)
                if idx == -1:
                    valid_finding = False
                    break
                start = idx
                end = idx + len(ev.redacted_excerpt)
                if (
                    ev.char_start is not None
                    and ev.char_end is not None
                    and turn.redacted_content[ev.char_start : ev.char_end] == ev.redacted_excerpt
                ):
                    start = ev.char_start
                    end = ev.char_end
                verified_evs.append(
                    EvidenceDraft(
                        evidence_type=EvidenceKind.UTTERANCE_SPAN.value,
                        turn_id=turn.turn_id,
                        redacted_excerpt=ev.redacted_excerpt,
                        char_start=start,
                        char_end=end,
                    )
                )

            elif ev.evidence_type == EvidenceKind.ACTION_RECORD.value:
                if ev.action_id is None:
                    valid_finding = False
                    break
                act = action_by_id.get(ev.action_id)
                if act is None:
                    valid_finding = False
                    break
                canonical_summary = (
                    f"{act.tool_name} [{act.action_status}] "
                    f"integrity={act.integrity_status} auth={act.auth_context_trust}"
                )
                verified_evs.append(
                    EvidenceDraft(
                        evidence_type=EvidenceKind.ACTION_RECORD.value,
                        action_id=act.action_id,
                        action_summary=canonical_summary,
                        action_field_path=ev.action_field_path,
                    )
                )

            elif ev.evidence_type == EvidenceKind.COVERAGE_CHECK.value:
                if (
                    ev.checked_turn_range is None
                    or ev.checked_speaker_role is None
                    or total_turns == 0
                ):
                    valid_finding = False
                    break
                # Backend certifies authoritative coverage check_summary
                certified_summary = (
                    f"Backend EvidenceVerifier certified {ev.checked_turn_range} "
                    f"(speaker={ev.checked_speaker_role}, call_coverage={call.coverage_status}, "
                    f"turns_inspected={total_turns})"
                )
                verified_evs.append(
                    EvidenceDraft(
                        evidence_type=EvidenceKind.COVERAGE_CHECK.value,
                        checked_turn_range=ev.checked_turn_range,
                        checked_speaker_role=ev.checked_speaker_role,
                        check_summary=certified_summary,
                    )
                )
            else:
                valid_finding = False
                break

        if valid_finding and verified_evs:
            verified.append(
                FindingDraft(
                    policy_id=draft.policy_id,
                    policy_version_id=draft.policy_version_id,
                    policy_code=draft.policy_code,
                    detector_type=draft.detector_type,
                    rule_id=draft.rule_id,
                    severity=draft.severity,
                    confidence_band=draft.confidence_band,
                    non_overridable=(
                        False if draft.detector_type == "CONTEXTUAL_AI" else draft.non_overridable
                    ),
                    rationale=draft.rationale,
                    evidence=verified_evs,
                )
            )
        else:
            rejected_policies.add(draft.policy_code)

    return VerifiedFindingsResult(
        verified_findings=verified, rejected_policy_codes=rejected_policies
    )
