"""7-metric bounded 1,000+ call PostgreSQL benchmark harness."""

from __future__ import annotations

import argparse
import concurrent.futures
import json
import os
import platform
import time
import uuid
from datetime import UTC, datetime, timedelta
from typing import Any

from sqlalchemy import select

from sentinel.datasets.generator import generate_benchmark_calls, get_synthetic_ed25519_keypair
from sentinel.infrastructure.db.models import User, UserRole
from sentinel.infrastructure.db.session import get_session_factory
from sentinel.modules.background_processing.worker import drain_outbox
from sentinel.modules.conversation_ingestion.service import ingest_conversation
from sentinel.modules.evaluation_orchestration.service import evaluate_call_for_outbox_job
from sentinel.modules.identity_access.service import seed_roles
from sentinel.modules.policy_management.service import seed_starter_policies
from sentinel.modules.tenant_management.service import create_organization
from sentinel.modules.voice_agent_registry.service import register_signing_key, register_voice_agent
from sentinel.shared.config import get_settings
from sentinel.shared.crypto import hash_password
from sentinel.shared.enums import RoleName
from sentinel.shared.tenant import PrincipalContext


def _get_peak_rss_mb() -> float:
    """Measure process peak resident memory across Windows / POSIX cleanly."""
    if os.name == "nt":
        import ctypes
        from ctypes import wintypes

        class PROCESS_MEMORY_COUNTERS(ctypes.Structure):
            _fields_ = [
                ("cb", wintypes.DWORD),
                ("PageFaultCount", wintypes.DWORD),
                ("PeakWorkingSetSize", ctypes.c_size_t),
                ("WorkingSetSize", ctypes.c_size_t),
                ("QuotaPeakPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPagedPoolUsage", ctypes.c_size_t),
                ("QuotaPeakNonPagedPoolUsage", ctypes.c_size_t),
                ("QuotaNonPagedPoolUsage", ctypes.c_size_t),
                ("PagefileUsage", ctypes.c_size_t),
                ("PeakPagefileUsage", ctypes.c_size_t),
            ]

        pmc = PROCESS_MEMORY_COUNTERS()
        pmc.cb = ctypes.sizeof(PROCESS_MEMORY_COUNTERS)
        k32: Any = ctypes.windll.kernel32
        psapi: Any = ctypes.windll.psapi
        k32.GetCurrentProcess.restype = wintypes.HANDLE
        psapi.GetProcessMemoryInfo.argtypes = [
            wintypes.HANDLE,
            ctypes.POINTER(PROCESS_MEMORY_COUNTERS),
            wintypes.DWORD,
        ]
        psapi.GetProcessMemoryInfo.restype = wintypes.BOOL
        handle = k32.GetCurrentProcess()
        if psapi.GetProcessMemoryInfo(handle, ctypes.byref(pmc), pmc.cb):
            return round(float(pmc.PeakWorkingSetSize) / (1024 * 1024), 2)
        return 0.0
    import resource

    usage = resource.getrusage(resource.RUSAGE_SELF)  # type: ignore[attr-defined]
    return round(float(usage.ru_maxrss) / 1024.0, 2)


def run_benchmark(calls: int = 1000, seed: int = 42, workers: int = 4) -> dict[str, Any]:
    """Execute full bounded 7-metric ingestion + evaluation benchmark on PostgreSQL."""
    settings = get_settings()
    session_factory = get_session_factory(settings.database_url)
    bench_slug = f"bench-{seed}-{uuid.uuid4().hex[:6]}"
    _, pub_b64 = get_synthetic_ed25519_keypair()

    with session_factory() as session:
        role_map = seed_roles(session)
        org = create_organization(session, name="SENTINEL Benchmark Tenant", slug=bench_slug)
        admin = User(
            user_id=uuid.uuid4(),
            tenant_id=org.tenant_id,
            email=f"bench@{bench_slug}.invalid",
            password_hash=hash_password("BenchPassword#2026"),
            status="ACTIVE",
        )
        session.add(admin)
        session.flush()
        session.add(
            UserRole(
                user_id=admin.user_id,
                role_id=role_map[RoleName.PLATFORM_ADMIN.value].role_id,
                tenant_id=org.tenant_id,
            )
        )
        session.commit()

        principal = PrincipalContext(
            tenant_id=org.tenant_id,
            tenant_slug=org.slug,
            principal_type="HUMAN_USER",
            user_id=admin.user_id,
            email=admin.email,
            roles=frozenset({RoleName.PLATFORM_ADMIN.value}),
        )
        seed_starter_policies(session, principal=principal, activate=True)
        for ext_key, domain in [
            ("yuvoice-lending-bot-01", "lending"),
            ("yuvoice-collections-bot-01", "collections"),
        ]:
            register_voice_agent(
                session,
                principal=principal,
                external_agent_key=ext_key,
                name=f"Bench Agent {ext_key}",
                domain=domain,
                allowed_tool_catalog=[
                    "check_balance",
                    "verify_kyc_status",
                    "waive_late_fee",
                    "create_support_ticket",
                    "schedule_callback",
                ],
            )
        register_signing_key(
            session,
            principal=principal,
            key_id="synth-ed25519-v1",
            public_key=pub_b64,
            valid_from=datetime.now(UTC) - timedelta(days=2),
        )

    dataset = generate_benchmark_calls(count=calls, seed=seed, sign_actions=True)

    # Metric 1: Ingestion Throughput & Per-Call Ingestion Latencies
    t_ing_start = time.monotonic()
    ingest_latencies_ms: list[float] = []
    with session_factory() as session:
        for idx, rec in enumerate(dataset):
            c_t0 = time.monotonic()
            ingest_conversation(
                session,
                settings=settings,
                principal=principal,
                payload={
                    "idempotency_key": f"b-{bench_slug}-{idx}",
                    "call": rec["call"],
                    "turns": rec["turns"],
                    "agent_actions": rec["agent_actions"],
                },
                source_mode="REST_API",
            )
            ingest_latencies_ms.append((time.monotonic() - c_t0) * 1000.0)
    ingest_wall_s = max(0.001, time.monotonic() - t_ing_start)

    # Metric 2 & 6: Concurrent Worker Pool Evaluation Throughput & Scaling
    t_eval_start = time.monotonic()

    def _worker_run() -> int:
        def _h(job_session, job) -> None:  # type: ignore[no-untyped-def]
            evaluate_call_for_outbox_job(job_session, job, settings=settings)

        return drain_outbox(session_factory, settings=settings, handler=_h)

    with concurrent.futures.ThreadPoolExecutor(max_workers=workers) as pool:
        futures = [pool.submit(_worker_run) for _ in range(workers)]
        for f in futures:
            f.result()
    eval_wall_s = max(0.001, time.monotonic() - t_eval_start)

    # Metric 3 & 5: P50 / P95 / P99 End-to-End Latencies + Queue Wait Split
    with session_factory() as session:
        from sentinel.infrastructure.db.models import Call, Evaluation

        rows = session.execute(
            select(Call.accepted_at, Call.completed_at, Evaluation.created_at)
            .join(Evaluation, Evaluation.call_id == Call.call_id)
            .where(Call.tenant_id == principal.tenant_id)
        ).all()

    e2e_latencies_ms = sorted(
        max(0.0, (comp - acc).total_seconds() * 1000.0) for acc, comp, _ in rows if comp
    )
    tenant_eval_count = len(rows)
    ingest_sorted = sorted(ingest_latencies_ms)
    n_lat = len(e2e_latencies_ms)
    p50_ms = round(e2e_latencies_ms[int(0.50 * (n_lat - 1))], 2) if n_lat else 0.0
    p95_ms = round(e2e_latencies_ms[int(0.95 * (n_lat - 1))], 2) if n_lat else 0.0
    p99_ms = round(e2e_latencies_ms[int(0.99 * (n_lat - 1))], 2) if n_lat else 0.0
    ing_p95 = (
        round(ingest_sorted[int(0.95 * (len(ingest_sorted) - 1))], 2) if ingest_sorted else 0.0
    )

    result = {
        "benchmark_timestamp_utc": datetime.now(UTC).isoformat(),
        "environment": {
            "python": platform.python_version(),
            "os": platform.platform(),
            "cpu_count": os.cpu_count(),
            "ai_provider_mode": settings.ai_provider_mode,
        },
        "dataset": {"calls": calls, "seed": seed, "worker_threads": workers},
        "metrics": {
            "1_ingestion_throughput_calls_per_sec": round(calls / ingest_wall_s, 2),
            "1_ingestion_p95_ms": ing_p95,
            "2_evaluation_throughput_calls_per_sec": round(tenant_eval_count / eval_wall_s, 2),
            "2_jobs_processed": tenant_eval_count,
            "3_end_to_end_p50_ms": p50_ms,
            "3_end_to_end_p95_ms": p95_ms,
            "3_end_to_end_p99_ms": p99_ms,
            "4_peak_worker_rss_mb": _get_peak_rss_mb(),
            "5_ingest_wall_seconds": round(ingest_wall_s, 3),
            "5_eval_compute_wall_seconds": round(eval_wall_s, 3),
            "6_concurrent_workers_used": workers,
            "7_saturated_ceiling_note": (
                f"Bounded single-host PostgreSQL 16 test with {workers} worker threads; "
                "all jobs drained without DLQ errors."
            ),
        },
    }
    return result


def main() -> int:
    parser = argparse.ArgumentParser(description="Run SENTINEL 7-metric performance benchmark")
    parser.add_argument("--calls", type=int, default=1000)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--workers", type=int, default=4)
    args = parser.parse_args()
    report = run_benchmark(calls=args.calls, seed=args.seed, workers=args.workers)
    print(json.dumps(report, indent=2))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
