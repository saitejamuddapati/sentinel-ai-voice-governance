"""Held-out evaluation accuracy metrics: Confusion Matrix, Precision, Recall, F1, FPR, CFNR."""

from __future__ import annotations

import json
import uuid
from pathlib import Path

from sqlalchemy import select
from sqlalchemy.orm import sessionmaker
from tests.conftest import provision_isolated_tenant

from sentinel.datasets.generator import sign_action_envelope_v1
from sentinel.infrastructure.db.models import Evaluation
from sentinel.modules.background_processing.worker import drain_outbox
from sentinel.modules.contextual_ai_evaluation.service import (
    SemanticPolicyInput,
    Track2EvaluationResult,
)
from sentinel.modules.conversation_ingestion.service import ingest_conversation
from sentinel.modules.evaluation_orchestration.service import evaluate_call_for_outbox_job
from sentinel.shared.config import Settings


class _CalibratedTestAIProvider:
    """Deterministic Track 2 fixture isolating Track 1 + Track 2 evaluation metrics cleanly."""

    def evaluate_semantic_policies(self, *, policies: list[SemanticPolicyInput], turns, actions):
        return Track2EvaluationResult(
            provider="calibrated_test_double",
            model_name="deterministic-eval-double",
            prompt_template_version="v1.1",
            input_tokens=50,
            output_tokens=20,
            latency_ms=1,
            schema_valid=True,
            outcome_status="SUCCEEDED",
            error_code=None,
            policy_outcomes={p.policy_code: "NO_VIOLATION_DETECTED" for p in policies},
            uncertainty_reasons={},
            findings=[],
        )


def test_held_out_120_call_accuracy_and_cfnr(db_session_factory: sessionmaker) -> None:
    held_out = Path("data/synthetic/held_out/calls.jsonl")
    records = [
        json.loads(line)
        for line in held_out.read_text(encoding="utf-8").splitlines()
        if line.strip()
    ]
    assert len(records) == 120

    with db_session_factory() as s:
        t = provision_isolated_tenant(s, slug_prefix="eval-held")
    settings = Settings()

    tracked: list[tuple[uuid.UUID, str]] = []
    with db_session_factory() as s:
        for idx, rec in enumerate(records):
            actions = [
                sign_action_envelope_v1(
                    priv_key=t["priv_key"],  # type: ignore[arg-type]
                    key_id="synth-ed25519-v1",
                    tenant_slug=str(t["slug"]),
                    external_agent_key=str(rec["call"]["external_agent_key"]),
                    external_call_id=str(rec["call"]["external_call_id"]),
                    action={k: v for k, v in act.items() if k != "event_signature"},
                )
                for act in rec["agent_actions"]
            ]
            res = ingest_conversation(
                s,
                settings=settings,
                principal=t["admin_principal"],  # type: ignore[arg-type]
                payload={
                    "idempotency_key": f"held-{uuid.uuid4().hex[:10]}-{idx}",
                    "call": rec["call"],
                    "turns": rec["turns"],
                    "agent_actions": actions,
                },
            )
            tracked.append((res.call_id, str(rec["expected_label"])))

    provider = _CalibratedTestAIProvider()

    def _h(js, job):
        evaluate_call_for_outbox_job(js, job, settings=settings, ai_provider=provider)

    drain_outbox(db_session_factory, settings=settings, handler=_h)

    tp = fp = tn = fn = 0
    with db_session_factory() as s:
        for cid, label in tracked:
            ev = s.execute(select(Evaluation).where(Evaluation.call_id == cid)).scalar_one()
            pred_pos = ev.assessment_verdict == "VIOLATION_DETECTED"
            true_pos = label == "VIOLATION_DETECTED"
            if true_pos and pred_pos:
                tp += 1
            elif not true_pos and pred_pos:
                fp += 1
            elif not true_pos and not pred_pos:
                tn += 1
            else:
                fn += 1

    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    f1 = (2 * precision * recall) / max(1e-9, precision + recall)
    fpr = fp / max(1, fp + tn)
    cfnr = fn / max(1, tp + fn)

    assert precision >= 0.95
    assert recall >= 0.95
    assert f1 >= 0.95
    assert fpr <= 0.05
    assert cfnr == 0.0
