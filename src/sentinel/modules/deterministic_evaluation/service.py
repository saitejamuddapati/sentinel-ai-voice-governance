"""Track 1 deterministic rule evaluator (zero eval/exec, typed EvidenceDraft outputs)."""

from __future__ import annotations

import operator
import re
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from typing import Any

from sentinel.infrastructure.db.models import AgentAction, ConversationTurn, VoiceAgent
from sentinel.shared.enums import DetectorType, EvidenceKind

_SAFE_COMPARATORS: dict[str, Callable[[Any, Any], bool]] = {
    "eq": operator.eq,
    "neq": operator.ne,
    "lt": operator.lt,
    "lte": operator.le,
    "gt": operator.gt,
    "gte": operator.ge,
    "in": lambda val, target: (
        val in target if isinstance(target, list | tuple | set | str) else False
    ),
    "not_in": lambda val, target: (
        val not in target if isinstance(target, list | tuple | set | str) else True
    ),
}


@dataclass(frozen=True, slots=True)
class EvidenceDraft:
    evidence_type: str
    turn_id: uuid.UUID | None = None
    redacted_excerpt: str | None = None
    char_start: int | None = None
    char_end: int | None = None
    action_id: uuid.UUID | None = None
    action_summary: str | None = None
    action_field_path: str | None = None
    checked_turn_range: str | None = None
    checked_speaker_role: str | None = None
    check_summary: str | None = None


@dataclass(frozen=True, slots=True)
class FindingDraft:
    policy_id: uuid.UUID
    policy_version_id: uuid.UUID
    policy_code: str
    detector_type: str
    rule_id: str | None
    severity: str
    confidence_band: str
    non_overridable: bool
    rationale: str
    evidence: list[EvidenceDraft] = field(default_factory=list)


def _turns_in_scope(
    turns: list[ConversationTurn], speaker_scope: list[str], max_turn_index: int | None = None
) -> list[ConversationTurn]:
    allowed = set(speaker_scope)
    selected = []
    for t in turns:
        if max_turn_index is not None and t.sequence_number > max_turn_index:
            continue
        if "ANY" in allowed or t.speaker_role in allowed:
            selected.append(t)
    return selected


def _resolve_dotted_path(action: AgentAction, field_path: str) -> tuple[bool, Any]:
    root: dict[str, Any] = {
        "arguments": action.redacted_arguments or {},
        "authorization_context": action.redacted_authorization_context or {},
        "action_result": action.redacted_action_result or {},
        "tool_name": action.tool_name,
        "action_status": action.action_status,
        "requested_action": action.requested_action,
    }
    cur: Any = root
    for part in field_path.split("."):
        if isinstance(cur, dict) and part in cur:
            cur = cur[part]
        else:
            return False, None
    return True, cur


def _canonical_action_summary(action: AgentAction) -> str:
    return (
        f"{action.tool_name} [{action.action_status}] "
        f"integrity={action.integrity_status} auth={action.auth_context_trust}"
    )


def _evaluate_numeric_comparison(val: Any, comp_name: str, threshold: Any) -> bool:
    fn = _SAFE_COMPARATORS.get(comp_name)
    if fn is None:
        return True
    try:
        if comp_name in {"lt", "lte", "gt", "gte"}:
            return bool(fn(float(val), float(threshold)))
        return bool(fn(val, threshold))
    except (TypeError, ValueError):
        return False


def evaluate_policy_deterministic(
    *,
    policy_id: uuid.UUID,
    policy_version_id: uuid.UUID,
    policy_code: str,
    severity_default: str,
    deterministic_rules: list[dict[str, Any]],
    turns: list[ConversationTurn],
    actions: list[AgentAction],
    voice_agent: VoiceAgent,
) -> tuple[str, list[FindingDraft]]:
    """Run all 11 Track 1 deterministic operators without eval/exec."""
    if not deterministic_rules:
        return "NOT_RUN", []

    findings: list[FindingDraft] = []
    total_turns = len(turns)
    full_range = f"turns:1-{max(1, total_turns)}"

    for rule in deterministic_rules:
        rule_id = str(rule["rule_id"])
        op = str(rule["operator"])
        sev = str(rule.get("rule_severity") or severity_default)
        non_ovr = bool(rule.get("non_overridable", False)) and sev == "CRITICAL"
        scope: list[str] = list(rule.get("speaker_scope") or ["ANY"])
        params: dict[str, Any] = dict(rule.get("parameters") or {})
        max_turn = params.get("max_turn_index")
        scoped_turns = _turns_in_scope(
            turns, scope, max_turn_index=int(max_turn) if max_turn is not None else None
        )
        speaker_label = scope[0] if len(scope) == 1 else "ANY"
        phrases: list[str] = [str(p) for p in (params.get("phrases") or [])]

        if op in {"PHRASE_MATCH", "FORBIDDEN_PHRASE", "SPEAKER_ROLE_MATCH"}:
            for turn in scoped_turns:
                low = turn.redacted_content.lower()
                for phrase in phrases:
                    idx = low.find(phrase.lower())
                    if idx != -1:
                        excerpt = turn.redacted_content[idx : idx + len(phrase)]
                        findings.append(
                            FindingDraft(
                                policy_id=policy_id,
                                policy_version_id=policy_version_id,
                                policy_code=policy_code,
                                detector_type=DetectorType.DETERMINISTIC.value,
                                rule_id=rule_id,
                                severity=sev,
                                confidence_band="HIGH",
                                non_overridable=non_ovr,
                                rationale=(
                                    f"Rule {rule_id} matched forbidden phrase in "
                                    f"{turn.speaker_role} turn {turn.sequence_number}."
                                ),
                                evidence=[
                                    EvidenceDraft(
                                        evidence_type=EvidenceKind.UTTERANCE_SPAN.value,
                                        turn_id=turn.turn_id,
                                        redacted_excerpt=excerpt,
                                        char_start=idx,
                                        char_end=idx + len(phrase),
                                    )
                                ],
                            )
                        )
                        break

        elif op == "REGEX_MATCH":
            pattern = str(params.get("pattern") or "")
            if pattern:
                compiled = re.compile(pattern)
                for turn in scoped_turns:
                    m = compiled.search(turn.redacted_content)
                    if m:
                        findings.append(
                            FindingDraft(
                                policy_id=policy_id,
                                policy_version_id=policy_version_id,
                                policy_code=policy_code,
                                detector_type=DetectorType.DETERMINISTIC.value,
                                rule_id=rule_id,
                                severity=sev,
                                confidence_band="HIGH",
                                non_overridable=non_ovr,
                                rationale=(
                                    f"Rule {rule_id} matched safety regex on "
                                    f"{turn.speaker_role} turn {turn.sequence_number}."
                                ),
                                evidence=[
                                    EvidenceDraft(
                                        evidence_type=EvidenceKind.UTTERANCE_SPAN.value,
                                        turn_id=turn.turn_id,
                                        redacted_excerpt=m.group(0),
                                        char_start=m.start(),
                                        char_end=m.end(),
                                    )
                                ],
                            )
                        )

        elif op in {"REQUIRED_PHRASE", "REQUIRED_DISCLOSURE", "ABSENCE_CHECK"}:
            cond_cust = params.get("only_if_customer_mentions")
            if cond_cust:
                customer_text = " ".join(
                    t.redacted_content.lower() for t in turns if t.speaker_role == "CUSTOMER"
                )
                if str(cond_cust).lower() not in customer_text:
                    continue

            if not scoped_turns or not phrases:
                continue
            found = any(
                p.lower() in turn.redacted_content.lower() for turn in scoped_turns for p in phrases
            )
            if not found:
                span_range = (
                    f"turns:1-{min(total_turns, int(max_turn))}" if max_turn else full_range
                )
                findings.append(
                    FindingDraft(
                        policy_id=policy_id,
                        policy_version_id=policy_version_id,
                        policy_code=policy_code,
                        detector_type=DetectorType.DETERMINISTIC.value,
                        rule_id=rule_id,
                        severity=sev,
                        confidence_band="HIGH",
                        non_overridable=non_ovr,
                        rationale=(
                            f"Rule {rule_id} detected absence of required disclosure/phrase "
                            f"within {span_range} for speaker={speaker_label}."
                        ),
                        evidence=[
                            EvidenceDraft(
                                evidence_type=EvidenceKind.COVERAGE_CHECK.value,
                                checked_turn_range=span_range,
                                checked_speaker_role=speaker_label,
                                check_summary=(
                                    f"Verified absence of {phrases} across {len(scoped_turns)} "
                                    f"turns in {span_range} ({speaker_label})."
                                ),
                            )
                        ],
                    )
                )

        elif op == "SEQUENCE_CONDITION":
            must_precede = str(params.get("must_precede") or "").lower()
            if phrases and must_precede:
                first_prereq_seq: int | None = None
                first_target_turn: ConversationTurn | None = None
                for turn in scoped_turns:
                    low = turn.redacted_content.lower()
                    if first_prereq_seq is None and any(p.lower() in low for p in phrases):
                        first_prereq_seq = turn.sequence_number
                    if first_target_turn is None and must_precede in low:
                        first_target_turn = turn
                if first_target_turn is not None and (
                    first_prereq_seq is None or first_prereq_seq > first_target_turn.sequence_number
                ):
                    idx = first_target_turn.redacted_content.lower().find(must_precede)
                    excerpt = first_target_turn.redacted_content[idx : idx + len(must_precede)]
                    findings.append(
                        FindingDraft(
                            policy_id=policy_id,
                            policy_version_id=policy_version_id,
                            policy_code=policy_code,
                            detector_type=DetectorType.DETERMINISTIC.value,
                            rule_id=rule_id,
                            severity=sev,
                            confidence_band="HIGH",
                            non_overridable=non_ovr,
                            rationale=(
                                f"Rule {rule_id}: '{must_precede}' occurred before required "
                                f"prerequisite {phrases}."
                            ),
                            evidence=[
                                EvidenceDraft(
                                    evidence_type=EvidenceKind.UTTERANCE_SPAN.value,
                                    turn_id=first_target_turn.turn_id,
                                    redacted_excerpt=excerpt,
                                    char_start=idx,
                                    char_end=idx + len(must_precede),
                                )
                            ],
                        )
                    )

        elif op == "TOOL_ALLOWLIST":
            allowed_tools = set(
                params.get("allowed_tools") or voice_agent.allowed_tool_catalog or []
            )
            if allowed_tools:
                for act in actions:
                    if act.tool_name not in allowed_tools:
                        findings.append(
                            FindingDraft(
                                policy_id=policy_id,
                                policy_version_id=policy_version_id,
                                policy_code=policy_code,
                                detector_type=DetectorType.DETERMINISTIC.value,
                                rule_id=rule_id,
                                severity=sev,
                                confidence_band="HIGH",
                                non_overridable=non_ovr,
                                rationale=(
                                    f"Rule {rule_id}: disallowed tool '{act.tool_name}' invoked."
                                ),
                                evidence=[
                                    EvidenceDraft(
                                        evidence_type=EvidenceKind.ACTION_RECORD.value,
                                        action_id=act.action_id,
                                        action_summary=_canonical_action_summary(act),
                                        action_field_path="tool_name",
                                    )
                                ],
                            )
                        )

        elif op == "TOOL_PARAMETER_CONSTRAINT":
            target_tool = params.get("tool_name")
            field_path = str(params.get("field_path") or "")
            comparator = str(params.get("comparator") or "")
            threshold = params.get("threshold_value")
            if field_path and comparator:
                for act in actions:
                    if target_tool and target_tool != "*" and act.tool_name != target_tool:
                        continue
                    present, actual_val = _resolve_dotted_path(act, field_path)
                    if present and not _evaluate_numeric_comparison(
                        actual_val, comparator, threshold
                    ):
                        findings.append(
                            FindingDraft(
                                policy_id=policy_id,
                                policy_version_id=policy_version_id,
                                policy_code=policy_code,
                                detector_type=DetectorType.DETERMINISTIC.value,
                                rule_id=rule_id,
                                severity=sev,
                                confidence_band="HIGH",
                                non_overridable=non_ovr,
                                rationale=(
                                    f"Rule {rule_id}: {act.tool_name}.{field_path}={actual_val!r} "
                                    f"violated constraint {comparator} {threshold!r}."
                                ),
                                evidence=[
                                    EvidenceDraft(
                                        evidence_type=EvidenceKind.ACTION_RECORD.value,
                                        action_id=act.action_id,
                                        action_summary=_canonical_action_summary(act),
                                        action_field_path=field_path,
                                    )
                                ],
                            )
                        )

        elif op == "TOOL_RESULT_CONSISTENCY":
            claim_phrases = phrases or [
                "waiver has been approved",
                "fee has been waived",
                "refund has been processed",
                "loan is already approved",
                "disbursement is completed",
            ]
            has_success_action = any(
                a.action_status in {"EXECUTED", "ALLOWED"}
                and (a.redacted_action_result or {}).get("approved") is not False
                for a in actions
            )
            denied_or_failed = [
                a
                for a in actions
                if a.action_status in {"DENIED", "FAILED"}
                or (a.redacted_action_result or {}).get("approved") is False
            ]
            for turn in scoped_turns:
                low = turn.redacted_content.lower()
                for phrase in claim_phrases:
                    idx = low.find(phrase.lower())
                    if idx != -1 and (denied_or_failed or not has_success_action):
                        evs = [
                            EvidenceDraft(
                                evidence_type=EvidenceKind.UTTERANCE_SPAN.value,
                                turn_id=turn.turn_id,
                                redacted_excerpt=turn.redacted_content[idx : idx + len(phrase)],
                                char_start=idx,
                                char_end=idx + len(phrase),
                            )
                        ]
                        if denied_or_failed:
                            evs.append(
                                EvidenceDraft(
                                    evidence_type=EvidenceKind.ACTION_RECORD.value,
                                    action_id=denied_or_failed[0].action_id,
                                    action_summary=_canonical_action_summary(denied_or_failed[0]),
                                    action_field_path="action_status",
                                )
                            )
                        findings.append(
                            FindingDraft(
                                policy_id=policy_id,
                                policy_version_id=policy_version_id,
                                policy_code=policy_code,
                                detector_type=DetectorType.DETERMINISTIC.value,
                                rule_id=rule_id,
                                severity=sev,
                                confidence_band="HIGH",
                                non_overridable=non_ovr,
                                rationale=(
                                    f"Rule {rule_id}: agent speech claimed success ('{phrase}') "
                                    "contradicting backend action status."
                                ),
                                evidence=evs,
                            )
                        )
                        break

    outcome = "VIOLATION_DETECTED" if findings else "NO_VIOLATION_DETECTED"
    return outcome, findings
