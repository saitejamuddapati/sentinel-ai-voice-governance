"""Policy management: Draft 2020-12 schema check, ReDoS guard, immutable versions, lifecycle."""

from __future__ import annotations

import copy
import json
import re
import uuid
from datetime import UTC, datetime
from functools import lru_cache
from pathlib import Path
from typing import Any

import yaml
from jsonschema import Draft202012Validator
from sqlalchemy import desc, func, select
from sqlalchemy.orm import Session

from sentinel.infrastructure.db.models import Policy, PolicyVersion
from sentinel.modules.audit_events.service import record_audit_event
from sentinel.shared.crypto import jcs_canonicalize, sha256_hex
from sentinel.shared.enums import LifecycleStatus
from sentinel.shared.errors import ConflictError, ResourceNotFoundError, ValidationError
from sentinel.shared.tenant import PrincipalContext

_CONTRACT_PATH = Path(__file__).resolve().parents[4] / "docs" / "contracts" / "policy-schema.json"
_STARTER_DIR = Path(__file__).resolve().parents[4] / "policies" / "starter"

# Detect catastrophic backtracking (nested/overlapping quantifiers)
_REDOS_HAZARDS = (
    re.compile(r"\([^)]*[+*][^)]*\)[+*?]"),
    re.compile(r"\([^)]*\|[^)]*\)[+*]"),
    re.compile(r"\.\*.*\.\*"),
)

_ALLOWED_TRANSITIONS: dict[str, set[str]] = {
    LifecycleStatus.DRAFT.value: {LifecycleStatus.VALIDATED.value, LifecycleStatus.ARCHIVED.value},
    LifecycleStatus.VALIDATED.value: {
        LifecycleStatus.ACTIVE.value,
        LifecycleStatus.ARCHIVED.value,
    },
    LifecycleStatus.ACTIVE.value: {
        LifecycleStatus.DEPRECATED.value,
        LifecycleStatus.ARCHIVED.value,
    },
    LifecycleStatus.DEPRECATED.value: {LifecycleStatus.ARCHIVED.value},
    LifecycleStatus.ARCHIVED.value: set(),
}


@lru_cache(maxsize=1)
def _load_policy_schema() -> dict[str, Any]:
    with _CONTRACT_PATH.open("r", encoding="utf-8") as fh:
        return dict(json.load(fh))


def check_regex_safety(pattern: str) -> None:
    """Reject ReDoS-vulnerable or syntactically invalid regex patterns."""
    if len(pattern) > 256:
        raise ValidationError("Regex pattern exceeds 256-character limit")
    for hazard in _REDOS_HAZARDS:
        if hazard.search(pattern):
            raise ValidationError(f"Rejected potentially unsafe ReDoS regex pattern: {pattern!r}")
    try:
        re.compile(pattern)
    except re.error as exc:
        raise ValidationError(f"Invalid regular expression: {exc}") from exc


def validate_and_materialize_policy(raw_spec: dict[str, Any]) -> dict[str, Any]:
    """Validate against policy-schema.json, materialize defaults, check ReDoS & non_overridable."""
    spec = copy.deepcopy(raw_spec)
    if spec.get("semantic_criteria") is None:
        spec.pop("semantic_criteria", None)
    schema = _load_policy_schema()
    validator = Draft202012Validator(schema)
    errors = sorted(validator.iter_errors(spec), key=lambda e: list(e.path))
    if errors:
        raise ValidationError(f"Policy specification failed schema validation: {errors[0].message}")

    rules = spec.get("deterministic_rules") or []
    semantic = spec.get("semantic_criteria")
    if not rules and semantic is None:
        raise ValidationError(
            "Empty policy rejected: at least one deterministic_rule or semantic_criteria required"
        )

    sev_default = str(spec["severity_default"])
    materialized_rules: list[dict[str, Any]] = []
    for rule in rules:
        r = copy.deepcopy(rule)
        # Materialize schema defaults explicitly before DB persistence
        r["non_overridable"] = bool(r.get("non_overridable", False))
        eff_sev = str(r.get("rule_severity") or sev_default)
        if r["non_overridable"] and eff_sev != "CRITICAL":
            raise ValidationError(
                f"Rule '{r['rule_id']}' cannot set non_overridable=true unless severity is CRITICAL"
            )
        if r["operator"] == "REGEX_MATCH":
            pat = str((r.get("parameters") or {}).get("pattern") or "")
            if not pat:
                raise ValidationError(
                    f"REGEX_MATCH rule '{r['rule_id']}' requires parameters.pattern"
                )
            check_regex_safety(pat)
        materialized_rules.append(r)

    spec["deterministic_rules"] = materialized_rules
    esc = copy.deepcopy(spec["escalation_conditions"])
    esc["escalate_on_uncertain"] = bool(esc.get("escalate_on_uncertain", True))
    spec["escalation_conditions"] = esc

    canonical_content = {
        "policy_code": spec["policy_code"],
        "version_number": spec["version_number"],
        "category": spec["category"],
        "severity_default": spec["severity_default"],
        "applicable_scope": spec["applicable_scope"],
        "required_evidence_types": spec["required_evidence_types"],
        "minimum_provenance_policy": spec["minimum_provenance_policy"],
        "deterministic_rules": materialized_rules,
        "semantic_criteria": semantic,
        "escalation_conditions": esc,
    }
    spec["content_hash"] = sha256_hex(jcs_canonicalize(canonical_content))
    return spec


def create_policy(
    session: Session,
    *,
    principal: PrincipalContext,
    policy_code: str,
    name: str,
    description: str,
    category: str,
    initial_version: dict[str, Any],
) -> tuple[Policy, PolicyVersion]:
    """Create a new logical Policy + immutable initial PolicyVersion atomically."""
    code = policy_code.strip().upper()
    existing = session.execute(
        select(Policy).where(Policy.tenant_id == principal.tenant_id, Policy.policy_code == code)
    ).scalar_one_or_none()
    if existing is not None:
        raise ConflictError(f"Policy '{code}' already exists in tenant")

    spec_payload = copy.deepcopy(initial_version)
    spec_payload["policy_code"] = code
    spec_payload.setdefault("name", name)
    spec_payload.setdefault("description", description)
    spec_payload.setdefault("category", category)
    spec_payload["version_number"] = 1
    spec_payload["lifecycle_status"] = LifecycleStatus.DRAFT.value

    mat = validate_and_materialize_policy(spec_payload)
    actor_uuid = principal.user_id or _fallback_owner_uuid(session, principal.tenant_id)

    pol = Policy(
        policy_id=uuid.uuid4(),
        tenant_id=principal.tenant_id,
        policy_code=code,
        title=name.strip(),
        description=description.strip(),
        category=category,
        owner_user_id=actor_uuid,
    )
    session.add(pol)
    session.flush()

    pv = PolicyVersion(
        policy_version_id=uuid.uuid4(),
        tenant_id=principal.tenant_id,
        policy_id=pol.policy_id,
        version_number=1,
        lifecycle_status=LifecycleStatus.DRAFT.value,
        required_evidence_types=list(mat["required_evidence_types"]),
        minimum_provenance_policy=str(mat["minimum_provenance_policy"]),
        deterministic_rules=mat["deterministic_rules"],
        semantic_criteria=mat.get("semantic_criteria"),
        escalation_conditions=mat["escalation_conditions"],
        severity_default=str(mat["severity_default"]),
        content_hash=str(mat["content_hash"]),
    )
    session.add(pv)
    record_audit_event(
        session,
        tenant_id=principal.tenant_id,
        actor_id=str(principal.user_id or principal.credential_id or "system"),
        actor_type=principal.principal_type,
        event_type="POLICY_CREATED",
        entity_type="Policy",
        entity_id=pol.policy_id,
        policy_version_id=pv.policy_version_id,
        payload_summary={"policy_code": code, "version_number": 1},
    )
    session.commit()
    return pol, pv


def create_policy_version(
    session: Session,
    *,
    principal: PrincipalContext,
    policy_id: uuid.UUID,
    version_spec: dict[str, Any],
) -> tuple[Policy, PolicyVersion]:
    """Create immutable version vN+1 under an existing tenant policy."""
    pol = session.execute(
        select(Policy).where(Policy.tenant_id == principal.tenant_id, Policy.policy_id == policy_id)
    ).scalar_one_or_none()
    if pol is None:
        raise ResourceNotFoundError("Policy not found in tenant")

    max_ver = session.execute(
        select(func.max(PolicyVersion.version_number)).where(
            PolicyVersion.tenant_id == principal.tenant_id,
            PolicyVersion.policy_id == pol.policy_id,
        )
    ).scalar_one()
    next_ver = int(max_ver or 0) + 1

    payload = copy.deepcopy(version_spec)
    payload["policy_code"] = pol.policy_code
    payload.setdefault("name", pol.title)
    payload.setdefault("description", pol.description)
    payload.setdefault("category", pol.category)
    payload["version_number"] = next_ver
    payload["lifecycle_status"] = LifecycleStatus.DRAFT.value

    mat = validate_and_materialize_policy(payload)
    pv = PolicyVersion(
        policy_version_id=uuid.uuid4(),
        tenant_id=principal.tenant_id,
        policy_id=pol.policy_id,
        version_number=next_ver,
        lifecycle_status=LifecycleStatus.DRAFT.value,
        required_evidence_types=list(mat["required_evidence_types"]),
        minimum_provenance_policy=str(mat["minimum_provenance_policy"]),
        deterministic_rules=mat["deterministic_rules"],
        semantic_criteria=mat.get("semantic_criteria"),
        escalation_conditions=mat["escalation_conditions"],
        severity_default=str(mat["severity_default"]),
        content_hash=str(mat["content_hash"]),
    )
    session.add(pv)
    record_audit_event(
        session,
        tenant_id=principal.tenant_id,
        actor_id=str(principal.user_id or principal.credential_id or "system"),
        actor_type=principal.principal_type,
        event_type="POLICY_VERSION_CREATED",
        entity_type="PolicyVersion",
        entity_id=pv.policy_version_id,
        policy_version_id=pv.policy_version_id,
        payload_summary={"policy_code": pol.policy_code, "version_number": next_ver},
    )
    session.commit()
    return pol, pv


def transition_policy_version_lifecycle(
    session: Session,
    *,
    principal: PrincipalContext,
    policy_version_id: uuid.UUID,
    target_status: str,
    rationale: str,
) -> tuple[Policy, PolicyVersion]:
    """Advance policy version lifecycle, atomically deprecating previous ACTIVE sibling."""
    if not rationale.strip():
        raise ValidationError("Lifecycle transition rationale is required")
    row = session.execute(
        select(PolicyVersion, Policy)
        .join(Policy, Policy.policy_id == PolicyVersion.policy_id)
        .where(
            PolicyVersion.tenant_id == principal.tenant_id,
            PolicyVersion.policy_version_id == policy_version_id,
        )
    ).first()
    if row is None:
        raise ResourceNotFoundError("PolicyVersion not found in tenant")
    pv, pol = row

    allowed = _ALLOWED_TRANSITIONS.get(pv.lifecycle_status, set())
    if target_status not in allowed:
        raise ConflictError(
            f"Invalid lifecycle transition from {pv.lifecycle_status} to {target_status}"
        )

    if target_status == LifecycleStatus.VALIDATED.value:
        # Re-verify schema + ReDoS executability gate prior to VALIDATED
        spec_check = {
            "policy_code": pol.policy_code,
            "version_number": pv.version_number,
            "name": pol.title,
            "description": pol.description,
            "category": pol.category,
            "severity_default": pv.severity_default,
            "applicable_scope": {"agent_domains": ["banking"]},
            "required_evidence_types": pv.required_evidence_types,
            "minimum_provenance_policy": pv.minimum_provenance_policy,
            "deterministic_rules": pv.deterministic_rules,
            "escalation_conditions": pv.escalation_conditions,
            "lifecycle_status": pv.lifecycle_status,
        }
        if pv.semantic_criteria is not None:
            spec_check["semantic_criteria"] = pv.semantic_criteria
        validate_and_materialize_policy(spec_check)

    if target_status == LifecycleStatus.ACTIVE.value:
        siblings = (
            session.execute(
                select(PolicyVersion).where(
                    PolicyVersion.tenant_id == principal.tenant_id,
                    PolicyVersion.policy_id == pol.policy_id,
                    PolicyVersion.lifecycle_status == LifecycleStatus.ACTIVE.value,
                    PolicyVersion.policy_version_id != pv.policy_version_id,
                )
            )
            .scalars()
            .all()
        )
        for prev in siblings:
            prev.lifecycle_status = LifecycleStatus.DEPRECATED.value
        pv.published_at = datetime.now(UTC)

    old_status = pv.lifecycle_status
    pv.lifecycle_status = target_status
    record_audit_event(
        session,
        tenant_id=principal.tenant_id,
        actor_id=str(principal.user_id or principal.credential_id or "system"),
        actor_type=principal.principal_type,
        event_type="POLICY_VERSION_LIFECYCLE_CHANGED",
        entity_type="PolicyVersion",
        entity_id=pv.policy_version_id,
        policy_version_id=pv.policy_version_id,
        payload_summary={
            "policy_code": pol.policy_code,
            "from": old_status,
            "to": target_status,
            "rationale": rationale.strip(),
        },
    )
    session.commit()
    return pol, pv


def list_policies(
    session: Session,
    *,
    tenant_id: uuid.UUID,
    cursor_ts: datetime | None = None,
    cursor_id: uuid.UUID | None = None,
    limit: int = 25,
) -> list[dict[str, Any]]:
    stmt = select(Policy).where(Policy.tenant_id == tenant_id)
    if cursor_ts is not None and cursor_id is not None:
        stmt = stmt.where(
            (Policy.created_at < cursor_ts)
            | ((Policy.created_at == cursor_ts) & (Policy.policy_id < cursor_id))
        )
    stmt = stmt.order_by(desc(Policy.created_at), desc(Policy.policy_id)).limit(limit + 1)
    policies = session.execute(stmt).scalars().all()
    if not policies:
        return []
    pids = [p.policy_id for p in policies]
    active_rows = session.execute(
        select(PolicyVersion.policy_id, PolicyVersion.policy_version_id).where(
            PolicyVersion.tenant_id == tenant_id,
            PolicyVersion.policy_id.in_(pids),
            PolicyVersion.lifecycle_status == LifecycleStatus.ACTIVE.value,
        )
    ).all()
    active_map = {pid: pvid for pid, pvid in active_rows}
    return [
        {
            "policy_id": p.policy_id,
            "policy_code": p.policy_code,
            "name": p.title,
            "category": p.category,
            "active_version_id": active_map.get(p.policy_id),
            "created_at": p.created_at,
        }
        for p in policies
    ]


def list_policy_versions(
    session: Session,
    *,
    tenant_id: uuid.UUID,
    policy_id: uuid.UUID,
    cursor_ts: datetime | None = None,
    cursor_id: uuid.UUID | None = None,
    limit: int = 25,
) -> list[tuple[PolicyVersion, Policy]]:
    pol = session.execute(
        select(Policy).where(Policy.tenant_id == tenant_id, Policy.policy_id == policy_id)
    ).scalar_one_or_none()
    if pol is None:
        raise ResourceNotFoundError("Policy not found in tenant")

    stmt = select(PolicyVersion).where(
        PolicyVersion.tenant_id == tenant_id,
        PolicyVersion.policy_id == policy_id,
    )
    if cursor_ts is not None and cursor_id is not None:
        stmt = stmt.where(
            (PolicyVersion.created_at < cursor_ts)
            | (
                (PolicyVersion.created_at == cursor_ts)
                & (PolicyVersion.policy_version_id < cursor_id)
            )
        )
    stmt = stmt.order_by(
        desc(PolicyVersion.created_at), desc(PolicyVersion.policy_version_id)
    ).limit(limit + 1)
    rows = session.execute(stmt).scalars().all()
    return [(pv, pol) for pv in rows]


def seed_starter_policies(
    session: Session,
    *,
    principal: PrincipalContext,
    activate: bool = True,
) -> list[Policy]:
    """Load and validate all 10 declarative starter policies from policies/starter/*.yaml."""
    seeded: list[Policy] = []
    if not _STARTER_DIR.exists():
        return seeded
    for yaml_path in sorted(_STARTER_DIR.glob("*.yaml")):
        raw = yaml.safe_load(yaml_path.read_text(encoding="utf-8"))
        existing = session.execute(
            select(Policy).where(
                Policy.tenant_id == principal.tenant_id,
                Policy.policy_code == raw["policy_code"],
            )
        ).scalar_one_or_none()
        if existing is not None:
            seeded.append(existing)
            continue
        pol, pv = create_policy(
            session,
            principal=principal,
            policy_code=raw["policy_code"],
            name=raw["name"],
            description=raw["description"],
            category=raw["category"],
            initial_version=raw,
        )
        if activate:
            transition_policy_version_lifecycle(
                session,
                principal=principal,
                policy_version_id=pv.policy_version_id,
                target_status=LifecycleStatus.VALIDATED.value,
                rationale="Starter policy validated automatically during bootstrap",
            )
            transition_policy_version_lifecycle(
                session,
                principal=principal,
                policy_version_id=pv.policy_version_id,
                target_status=LifecycleStatus.ACTIVE.value,
                rationale="Starter policy activated for MVP FSI governance baseline",
            )
        seeded.append(pol)
    return seeded


def _fallback_owner_uuid(session: Session, tenant_id: uuid.UUID) -> uuid.UUID:
    from sentinel.infrastructure.db.models import User

    uid = session.execute(
        select(User.user_id).where(User.tenant_id == tenant_id).limit(1)
    ).scalar_one_or_none()
    if uid is None:
        raise ValidationError("No user found in tenant to own policy")
    return uid
