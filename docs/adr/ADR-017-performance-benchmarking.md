# ADR-017: Benchmarking and Load-Test Strategy

- **1. Decision ID:** `ADR-017`
- **2. Title:** 7-Metric Bounded Sustained Benchmark (`TEST-009a`) + Pytest/HTTPX/Schemathesis/Playwright Suite
- **3. Status:** Accepted (Phase 1; Updated Phase 1.1)
- **4. Context:** `YUBI-001` requires 100k/day capacity, `YUBI-008` requires ≤3-min one-command sample E2E execution (`TEST-003`), and Phase 0.3 mandates separating mock/offline vs. real external-provider throughput (`TEST-009a`).
- **5. Problem:** Design a reproducible test and performance validation architecture that covers correctness, invariants, security, and scale honestly.
- **6. Options Considered:** (A) `pytest` + `httpx` + `Schemathesis` (OpenAPI 3.1 fuzz/contract) + `Playwright` + Python `asyncio` bounded 7-metric benchmark harness (exact package versions locked in `uv.lock` / `package-lock.json` in Phase 2); (B) Ad-hoc manual curl tests + unverified 24h estimates.
- **7. Advantages:** Automated, deterministic, separates `TEST-003` (≤180s sample run) from `TEST-009a` (bounded 1,000–5,000 call sustained throughput run reporting 7 independent metrics) and `TEST-009b` (`SHOULD HAVE` 25/s stress).
- **8. Disadvantages:** Real external LLM throughput benchmarks depend on external rate limits and API keys when executed live.
- **9. Selected Approach:** **Option A — Layered Pytest/HTTPX/Schemathesis/Playwright + Bounded 7-Metric Benchmark Harness.**
- **10. Reasons:** Directly satisfies `TEST-001`..`TEST-020` with honest, reproducible telemetry.
- **11. Security Implications:** All test/benchmark fixtures are 100% synthetic (`SEC-018`); BOLA and labeled PII leak scans run automatically (`TEST-007`).
- **12. Performance Implications:** Bounded 1,000–5,000 call benchmark runs in <60s locally while proving sustained ≥2.78 calls/s pipeline throughput and 100% completion accounting.
- **13. Alternatives Rejected:** Option B (unreproducible and fails `YUBI-005` / `YUBI-012`).
- **14. Future Reconsideration Conditions:** Add distributed Locust/k6 multi-node load generators when benchmarking clustered Kubernetes deployments.
