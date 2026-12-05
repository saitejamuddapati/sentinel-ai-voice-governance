# 08 – Observability Design

**Document Purpose:** Define SENTINEL's OpenTelemetry-compatible observability architecture (`Workstream M`, `ADR-011`, `NFR-016`, `FR-037`) across Logs, Metrics, Traces, Health/Readiness probes, and Alerting.

---

## 1. Three Correlated Telemetry Signals

### A. Distributed Traces (OpenTelemetry Python SDK)
- **Correlation:** FastAPI middleware extracts or creates W3C `traceparent` (`trace_id`, `span_id`). `outbox_events.traceparent` carries context across the async boundary into worker spans (`REF-007`).
- **Span Hierarchy per Call:**
  - `sentinel.ingest_call` (API span: auth, schema/depth validation, pre-redaction Ed25519 signature verification, keyed HMAC computation, fail-closed Approach A PII redaction across turns/metadata/actions, idempotency, DB commit)
  - `sentinel.worker.process_call` (Worker root span linked to ingestion `trace_id`)
    - `sentinel.coverage_and_order` (turn sorting, speaker map, coverage flags)
    - `sentinel.action_provenance` (policy provenance check over persisted verification metadata + contradiction analysis)
    - `sentinel.eval.track1` (deterministic rule execution)
    - `sentinel.eval.track2` (`gen_ai.provider.name`, `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `schema_valid`, `policy_results_count`)
    - `sentinel.aggregate_and_persist` (evidence verifier, per-policy coverage outcome, incident, audit)

### B. Structured JSON Logs (`structlog`)
- **Mandatory Fields:** `timestamp` (UTC ISO-8601), `level`, `service` (`api` | `worker`), `event`, `trace_id`, `span_id`, `tenant_id`, `call_id`, `evaluation_id`, `duration_ms`.
- **PII Scrubbing Processor (`SEC-010`, `COR-008`, `COR-010`):** Redacts keys (`authorization`, `api_key`, `password`, `content`, `raw_transcript`, `arguments`, `authorization_context`, `action_result`, `event_signature`, `raw_content_hmac`, `normalized_content_hmac`, `payload_hmac`) and applies regex scrubbing on string values so zero raw PII, credentials, or pre-redaction digests ever reach stdout/log sinks.

### C. Metrics (Prometheus `/metrics` & OTLP Export)
| Metric Name | Type | Labels | Purpose |
| :--- | :--- | :--- | :--- |
| `sentinel_calls_ingested_total` | Counter | `tenant_id`, `status` (`accepted`, `duplicate`, `rejected`) | Ingestion throughput & dedup rate. |
| `sentinel_evaluations_completed_total` | Counter | `processing_status`, `assessment_verdict`, `coverage_status` | Audit outcomes & degraded/failure rate. |
| `sentinel_stage_duration_seconds` | Histogram | `stage` (`ingest_redact`, `coverage_provenance`, `track1`, `track2`, `aggregate`) | `P50`, `P95`, `P99` per-stage latency. |
| `sentinel_queue_lag_seconds` | Histogram | `job_type` | `completed_at - accepted_at` SLA tracking (`ASM-010`). |
| `sentinel_outbox_pending_depth` | Gauge | `status` (`PENDING`, `PROCESSING`, `QUARANTINED_DLQ`) | Queue backlog & DLQ growth. |
| `sentinel_ai_provider_requests_total` | Counter | `provider`, `model`, `outcome` (`ok`, `timeout`, `rate_limit`, `schema_error`) | Provider reliability & `429` tracking. |
| `sentinel_ai_tokens_total` | Counter | `provider`, `model`, `direction` (`input`, `output`) | Token usage & cost estimation (`NFR-024`). |

---

## 2. Health Checks, Alerts & Error Budgets

- **Readiness (`GET /readyz`):** Operational route outside `/api/v1`; verifies PostgreSQL connection (`SELECT 1`), Alembic migration head match, and worker heartbeat recency (`503 Service Unavailable` if unready).
- **Liveness (`GET /healthz`):** Operational route outside `/api/v1`; returns `200 OK` if process event loop is responsive.
- **Alert Conditions:**
  1. `QUARANTINED_DLQ` count > 0 in 5m window (poison pill / schema drift alert).
  2. `COMPLETED_DEGRADED` or `FAILED` evaluation rate > 5% over 5m (AI provider outage or schema gate failure).
  3. `sentinel_queue_lag_seconds` P95 > 30s sustained for 10m (scale-out worker trigger).
  4. `CROSS_TENANT_ACCESS_DENIED` or `INVALID_SIGNATURE` spike (security investigation trigger).
- **Provisional Error Budget:** For production (`ASM-014` 99.9% API availability = ~43.2 min/month downtime budget) and 0% silent audit loss (`INV-001` non-negotiable invariant).
