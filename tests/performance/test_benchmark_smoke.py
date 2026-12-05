"""Bounded PostgreSQL performance benchmark smoke verification."""

from __future__ import annotations

from sentinel.benchmarks.runner import run_benchmark


def test_bounded_postgres_benchmark_smoke_reports_all_7_metrics() -> None:
    report = run_benchmark(calls=100, seed=7, workers=2)
    m = report["metrics"]
    assert m["1_ingestion_throughput_calls_per_sec"] > 5.0
    assert m["2_evaluation_throughput_calls_per_sec"] > 5.0
    assert m["2_jobs_processed"] == 100
    assert m["3_end_to_end_p95_ms"] >= m["3_end_to_end_p50_ms"]
    assert "4_peak_worker_rss_mb" in m
    assert m["6_concurrent_workers_used"] == 2
