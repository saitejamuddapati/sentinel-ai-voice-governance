# ADR-001: Overall Application Architecture

- **1. Decision ID:** `ADR-001`
- **2. Title:** Modular Monolith with Separate Background Worker Processes
- **3. Status:** Accepted (Phase 1)
- **4. Context:** SENTINEL must audit 100,000 daily calls (`YUBI-001` ≈ 1.16 calls/s mean, 2.78 calls/s over 10h) while building and running end-to-end on sample data via a single command in ≤3 minutes (`YUBI-008`) and maintaining clean domain boundaries (`YUBI-004`, `NFR-014`).
- **5. Problem:** Choosing between a single-process script, a modular monolith + separate worker process, or distributed microservices.
- **6. Options Considered:** (A) Single-process synchronous API; (B) Modular monolith (API process + isolated Worker process(es) sharing domain packages & PostgreSQL); (C) Multi-service microservices architecture.
- **7. Advantages:** Option B provides strict module boundaries via Python packages and ports, asynchronous worker scaling for slow LLM calls, zero distributed-network serialization tax across 20 internal domains, and fast ≤3-minute Docker Compose startup.
- **8. Disadvantages:** Requires disciplined package import boundaries (prevented via import-linter/module rules) and shared DB schema ownership.
- **9. Selected Approach:** **Option B — Modular Monolith with Separate Background Worker Processes.**
- **10. Reasons:** At 1.16–2.78 calls/s (25/s burst), microservices add network latency, operational orchestration overhead, and failure modes with zero throughput benefit, whereas synchronous-only APIs would block HTTP clients during multi-second LLM calls (`NFR-003`).
- **11. Security Implications:** Clear trust boundaries between public-facing API process, internal DB/outbox, and stateless worker processes; evaluators in workers hold zero outbound mutation credentials (`INV-013`).
- **12. Performance Implications:** API ingestion responds in milliseconds (`202 Accepted`) while workers scale horizontally (`--scale worker=N`) to drain evaluation queues.
- **13. Alternatives Rejected:** Option A (blocks HTTP requests on LLM timeouts); Option C (unjustified operational complexity for 100k/day workload).
- **14. Future Reconsideration Conditions:** Split Track 2 AI workers or PII NLP services into dedicated deployable services if sustained traffic exceeds ~500 calls/s or GPU-specific scaling is needed.
