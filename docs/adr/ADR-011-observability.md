# ADR-011: Observability Architecture

- **1. Decision ID:** `ADR-011`
- **2. Title:** OpenTelemetry Python SDK + `structlog` PII-Scrubbed Telemetry & Root Health Probes
- **3. Status:** Accepted (Phase 1; Updated Phase 1.1)
- **4. Context:** `NFR-016`, `FR-037`, and `REF-007` require unified distributed traces, structured logs, and latency/throughput/cost metrics across API ingestion and background workers without leaking PII (`SEC-010`).
- **5. Problem:** Correlate API requests with async `outbox_events` worker execution and Track 1/2 latency breakdowns cleanly.
- **6. Options Considered:** (A) OpenTelemetry Python SDK + `structlog` JSON logging + Prometheus `/metrics` / OTLP exporter + root-hosted `/healthz` and `/readyz` probes (outside `/api/v1`); (B) Python `logging` + custom print statements; (C) Proprietary SaaS APM SDK.
- **7. Advantages:** Vendor-neutral OTLP standard (`REF-007`), W3C `traceparent` stored inside `outbox_events` to link async worker spans to ingestion traces, zero-PII `structlog` processor pipeline, and built-in histogram percentiles (`P50`/`P95`/`P99`).
- **8. Disadvantages:** Requires discipline to configure OTLP exporter gracefully (no-op/console fallback in offline evaluation runs).
- **9. Selected Approach:** **Option A — OpenTelemetry Python SDK + `structlog` + Prometheus/OTLP Metrics + Root `/healthz` & `/readyz`.**
- **10. Reasons:** Meets enterprise observability standards (`NFR-016`) and supports the 7-metric benchmark harness (`TEST-009a`) natively while keeping exact library versions resolved in `uv.lock` in Phase 2.
- **11. Security Implications:** Mandatory `structlog` redaction processor strips auth headers, secrets, and raw transcript fields (`SEC-010`, `INV-006`).
- **12. Performance Implications:** Lightweight in-process histograms and async OTLP batch span exporter add negligible (<1%) overhead.
- **13. Alternatives Rejected:** Option B (unstructured logs break trace correlation); Option C (SaaS lock-in breaks offline evaluation).
- **14. Future Reconsideration Conditions:** Add Grafana/Tempo/Prometheus stack profile in production Helm charts without changing application instrumentation.
