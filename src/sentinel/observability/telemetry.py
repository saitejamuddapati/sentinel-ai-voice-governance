"""Prometheus metrics and W3C Trace Context helpers."""

from __future__ import annotations

import secrets

from prometheus_client import Counter, Gauge, Histogram

INGESTION_COUNTER = Counter(
    "sentinel_ingestion_requests_total",
    "Total ingestion requests by outcome",
    ["outcome"],
)

EVALUATION_LATENCY_MS = Histogram(
    "sentinel_evaluation_latency_ms",
    "End-to-end worker evaluation latency in milliseconds",
    ["status"],
    buckets=(5, 10, 25, 50, 100, 250, 500, 1000, 2500, 5000, 10000),
)

TRACK2_REQUEST_COUNTER = Counter(
    "sentinel_track2_requests_total",
    "Track 2 AI evaluation attempts by outcome",
    ["provider", "outcome"],
)

OUTBOX_QUEUE_DEPTH = Gauge(
    "sentinel_outbox_pending_jobs",
    "Current count of pending or processing outbox jobs",
)


def parse_or_generate_traceparent(header_value: str | None) -> tuple[str, str]:
    """Return (trace_id, traceparent_header) per W3C Trace Context."""
    if header_value:
        parts = header_value.strip().split("-")
        if len(parts) == 4 and len(parts[1]) == 32 and len(parts[2]) == 16:
            return parts[1], header_value.strip()
    trace_id = secrets.token_hex(16)
    span_id = secrets.token_hex(8)
    return trace_id, f"00-{trace_id}-{span_id}-01"
