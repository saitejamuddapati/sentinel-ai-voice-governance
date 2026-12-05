"""SENTINEL CLI entrypoints: bootstrap-demo, worker, ingest-batch, eval-batch."""

from __future__ import annotations

import argparse
import json
import sys
import time
import uuid
from pathlib import Path

from sqlalchemy import select

from sentinel.infrastructure.db.models import Evaluation, Organization, User, VoiceAgent
from sentinel.infrastructure.db.session import get_session_factory
from sentinel.modules.background_processing.worker import drain_outbox, process_one_batch
from sentinel.modules.conversation_ingestion.service import ingest_conversation
from sentinel.modules.evaluation_orchestration.service import evaluate_call_for_outbox_job
from sentinel.modules.identity_access.service import create_tenant_user, seed_roles
from sentinel.modules.integration_adapters.service import normalize_ingest_payload
from sentinel.modules.policy_management.service import seed_starter_policies
from sentinel.modules.tenant_management.service import create_organization
from sentinel.modules.voice_agent_registry.service import register_voice_agent
from sentinel.observability.logging import configure_logging, get_logger
from sentinel.shared.config import get_settings
from sentinel.shared.crypto import hash_password
from sentinel.shared.enums import RoleName
from sentinel.shared.tenant import PrincipalContext

logger = get_logger("sentinel.cli")


def cmd_bootstrap_demo() -> int:
    """Idempotently seed demo tenant, RBAC users (6 roles), agents, and 10 FSI policies."""
    settings = get_settings()
    configure_logging(settings.log_level)
    session_factory = get_session_factory(settings.database_url)
    with session_factory() as session:
        role_map = seed_roles(session)
        org = session.execute(
            select(Organization).where(Organization.slug == "yubi-demo")
        ).scalar_one_or_none()
        if org is None:
            org = create_organization(
                session, name="Yubi Demo Financial Services", slug="yubi-demo"
            )
            session.commit()

        admin_email = "admin@yubi-demo.invalid"
        admin_user = session.execute(
            select(User).where(User.tenant_id == org.tenant_id, User.email == admin_email)
        ).scalar_one_or_none()
        if admin_user is None:
            from sentinel.infrastructure.db.models import UserRole

            admin_user = User(
                user_id=uuid.uuid4(),
                tenant_id=org.tenant_id,
                email=admin_email,
                password_hash=hash_password(settings.bootstrap_admin_password),
                status="ACTIVE",
            )
            session.add(admin_user)
            session.flush()
            for rname in [
                RoleName.PLATFORM_ADMIN.value,
                RoleName.ORG_ADMIN.value,
                RoleName.COMPLIANCE_ADMIN.value,
                RoleName.SAFETY_REVIEWER.value,
            ]:
                session.add(
                    UserRole(
                        user_id=admin_user.user_id,
                        role_id=role_map[rname].role_id,
                        tenant_id=org.tenant_id,
                    )
                )
            session.commit()

        principal = PrincipalContext(
            tenant_id=org.tenant_id,
            tenant_slug=org.slug,
            principal_type="HUMAN_USER",
            user_id=admin_user.user_id,
            email=admin_user.email,
            roles=frozenset(
                {
                    RoleName.PLATFORM_ADMIN.value,
                    RoleName.ORG_ADMIN.value,
                    RoleName.COMPLIANCE_ADMIN.value,
                    RoleName.SAFETY_REVIEWER.value,
                }
            ),
        )

        # Ensure role-separated reviewer/auditor/integration demo accounts exist too
        for email, role_list in [
            ("reviewer@yubi-demo.invalid", [RoleName.SAFETY_REVIEWER.value]),
            ("auditor@yubi-demo.invalid", [RoleName.AUDITOR.value]),
            ("compliance@yubi-demo.invalid", [RoleName.COMPLIANCE_ADMIN.value]),
            ("integration@yubi-demo.invalid", [RoleName.INTEGRATION_DEV.value]),
        ]:
            exists = session.execute(
                select(User).where(User.tenant_id == org.tenant_id, User.email == email)
            ).scalar_one_or_none()
            if exists is None:
                create_tenant_user(
                    session,
                    principal=principal,
                    email=email,
                    password=settings.bootstrap_admin_password,
                    roles=role_list,
                )

        policies = seed_starter_policies(session, principal=principal, activate=True)

        for ext_key, name, domain, tools in [
            (
                "yuvoice-lending-bot-01",
                "YuVoice Consumer Lending Concierge",
                "lending",
                ["check_balance", "verify_kyc_status", "waive_late_fee", "create_support_ticket"],
            ),
            (
                "yuvoice-collections-bot-01",
                "YuVoice Collections Repayment Assistant",
                "collections",
                ["check_balance", "schedule_callback", "create_support_ticket"],
            ),
        ]:
            agent = session.execute(
                select(VoiceAgent).where(
                    VoiceAgent.tenant_id == org.tenant_id,
                    VoiceAgent.external_agent_key == ext_key,
                )
            ).scalar_one_or_none()
            if agent is None:
                register_voice_agent(
                    session,
                    principal=principal,
                    external_agent_key=ext_key,
                    name=name,
                    domain=domain,
                    allowed_tool_catalog=tools,
                )

        print(
            json.dumps(
                {
                    "status": "ok",
                    "tenant_slug": org.slug,
                    "tenant_id": str(org.tenant_id),
                    "policies_seeded": len(policies),
                }
            )
        )
    return 0


def cmd_worker(once: bool = False) -> int:
    settings = get_settings()
    configure_logging(settings.log_level)
    session_factory = get_session_factory(settings.database_url)

    def _handle(job_session, job) -> None:  # type: ignore[no-untyped-def]
        evaluate_call_for_outbox_job(job_session, job, settings=settings)

    if once:
        processed = drain_outbox(session_factory, settings=settings, handler=_handle)
        print(json.dumps({"processed": processed}))
        return 0

    logger.info("worker_started", poll_interval=settings.worker_poll_interval_seconds)
    while True:
        count = process_one_batch(session_factory, settings=settings, handler=_handle)
        if count == 0:
            time.sleep(settings.worker_poll_interval_seconds)
    return 0


def cmd_eval_batch(input_path: Path, tenant_slug: str = "yubi-demo") -> int:
    """Ingest JSON/JSONL dataset file cleanly and run full synchronous worker drain."""
    settings = get_settings()
    configure_logging(settings.log_level)
    session_factory = get_session_factory(settings.database_url)

    if not input_path.exists():
        print(json.dumps({"error": f"Input file not found: {input_path}"}), file=sys.stderr)
        return 1

    records: list[dict[str, object]] = []
    text = input_path.read_text(encoding="utf-8").strip()
    if input_path.suffix.lower() == ".jsonl":
        for line in text.splitlines():
            if line.strip():
                records.append(json.loads(line))
    else:
        parsed = json.loads(text)
        records = parsed if isinstance(parsed, list) else parsed.get("calls", [parsed])

    t0 = time.monotonic()
    ingested_call_ids: list[uuid.UUID] = []
    with session_factory() as session:
        org = session.execute(
            select(Organization).where(Organization.slug == tenant_slug)
        ).scalar_one_or_none()
        if org is None:
            print(
                json.dumps({"error": f"Tenant '{tenant_slug}' not bootstrapped"}), file=sys.stderr
            )
            return 1
        principal = PrincipalContext(
            tenant_id=org.tenant_id,
            tenant_slug=org.slug,
            principal_type="API_CREDENTIAL",
            credential_id=uuid.UUID(int=0),
            scopes=frozenset({"calls:ingest"}),
        )
        for idx, rec in enumerate(records):
            payload = normalize_ingest_payload(rec)
            if not payload.get("idempotency_key"):
                ext_id = str((payload.get("call") or {}).get("external_call_id") or idx)
                payload = {**payload, "idempotency_key": f"cli-eval-{ext_id}"}
            res = ingest_conversation(
                session,
                settings=settings,
                principal=principal,
                payload=payload,
                source_mode="BATCH_CLI",
            )
            ingested_call_ids.append(res.call_id)

    def _handle(job_session, job) -> None:  # type: ignore[no-untyped-def]
        evaluate_call_for_outbox_job(job_session, job, settings=settings)

    processed = drain_outbox(session_factory, settings=settings, handler=_handle)
    elapsed_ms = round((time.monotonic() - t0) * 1000.0, 2)

    verdict_counts: dict[str, int] = {}
    with session_factory() as session:
        evals = (
            session.execute(
                select(Evaluation.assessment_verdict).where(
                    Evaluation.call_id.in_(ingested_call_ids)
                )
            )
            .scalars()
            .all()
        )
        for v in evals:
            verdict_counts[v] = verdict_counts.get(v, 0) + 1

    print(
        json.dumps(
            {
                "input_file": str(input_path),
                "calls_submitted": len(records),
                "jobs_processed": processed,
                "verdict_counts": verdict_counts,
                "elapsed_ms": elapsed_ms,
            },
            indent=2,
        )
    )
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="sentinel", description="SENTINEL Governance CLI")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser(
        "bootstrap-demo", help="Seed roles, demo tenant/users, agents, & starter policies"
    )
    p_worker = sub.add_parser("worker", help="Run PostgreSQL SKIP LOCKED evaluation worker")
    p_worker.add_argument("--once", action="store_true", help="Drain pending queue and exit")
    p_eval = sub.add_parser("eval-batch", help="Ingest dataset and run full evaluation pipeline")
    p_eval.add_argument("input", type=Path, help="Path to JSON/JSONL dataset file")
    p_eval.add_argument("--tenant", default="yubi-demo")

    args = parser.parse_args(argv)
    if args.command == "bootstrap-demo":
        return cmd_bootstrap_demo()
    if args.command == "worker":
        return cmd_worker(once=args.once)
    if args.command == "eval-batch":
        return cmd_eval_batch(args.input, tenant_slug=args.tenant)
    return 1


if __name__ == "__main__":
    raise SystemExit(main())
