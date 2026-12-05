# 09 – Performance and Capacity Model

**Document Purpose:** Specify SENTINEL's capacity model (`Workstream N`) for 100,000 daily calls (`YUBI-001`), explicitly separating mock/offline from real external-provider throughput and documenting all extrapolation formulas without fabricating benchmark results.

---

## 1. Workload Baseline & Arrival Rates (From Phase 0)

- **Daily Target (`YUBI-001`):** $100{,}000 \text{ calls/day}$
  - 24-hour uniform mean arrival rate: $\lambda_{24\text{h}} = \frac{100{,}000}{86{,}400} \approx \mathbf{1.16 \text{ calls/s}}$
  - Provisional 10-hour business-day rate (`ASM-007`): $\lambda_{10\text{h}} = \frac{100{,}000}{36{,}000} \approx \mathbf{2.78 \text{ calls/s}}$
  - Provisional 5×–10× stress (`ASM-007`): $\mathbf{6\text{–}12 \text{ calls/s}}$
  - Provisional short-burst stress (`ASM-020`): $\mathbf{25 \text{ calls/s}}$
- **Provisional Payload Profile (`ASM-008`, `ASM-009`):** Mean ~25–40 turns (~3–5 min call); max cap **500 turns / 1 MB**.

---

## 2. Seven Separated Measurement Dimensions (`TEST-009a`, `TEST-018`)

1. **Ingestion Throughput ($\text{calls/s}$):** FastAPI async endpoint + synchronous in-memory `raw_content_sha256`, Unicode NFC normalization, deterministic PII/argument redaction (Approach A), and single PostgreSQL tx (`ingestion_events` + redacted `calls`/`turns`/`agent_actions` + `outbox_events`).
2. **Track 1 Deterministic Throughput ($\text{calls/s}$):** CPU-bound evaluation over already normalized, redacted canonical turns + `pii_entities_detected` metadata + 5-dimension provenance metadata + 11 safe deterministic operators (`NFR-002` provisional target: `P95 ≤ 50 ms`).
3. **Track 2 Contextual AI Throughput ($\text{calls/s}$):** **Strictly separated** into:
   - *Offline / Mocked Evaluator Mode* (for `TEST-003` ≤180s deterministic E2E & pipeline overhead benchmarking—**never used to claim external LLM API capacity**).
   - *Live External / Local LLM Provider Mode* (governed by provider RPM/TPM limits and network RTT; provisional service-time target `ASM-013`: `P50 ≤ 2.0 s`, `P95 ≤ 5.0 s`, `P99 ≤ 10.0 s`).
4. **Full End-to-End Throughput ($\text{calls/s}$):** Ingestion → Worker claim → Track 1 + Track 2 → Persistence.
5. **Queue Completion Latency:** `completed_at - accepted_at` (`ASM-010` provisional normal-load `P95 ≤ 30 s`).
6. **Provider Rate Limits & Failure Rates:** Count and % of `429`, `5xx`, timeouts, and `COMPLETED_DEGRADED` outcomes.
7. **Token Usage & Estimated Processing Cost:** Mean input/output tokens per call (`ASM-015` provisional ~1,500–4,000 input + 300–600 output tokens) × consolidated rubric passes (`ASM-016`: 1 call rather than $N$ policy calls).

---

## 3. Capacity, Concurrency, DB Pool & Cost Formulas

### A. Worker Concurrency Sizing (Illustrative Little's Law Planning)
Let $\bar{W}_{\text{total}}$ be the **arithmetic mean** worker processing time per call (including I/O waits, never P50 median). Required concurrent in-flight slots $C$:
$$C_{\text{min}} = \lambda \cdot \bar{W}_{\text{total}}$$
- **Track 1 / Offline Mode** (assuming illustrative $\bar{W} = 0.05\text{ s}$): at $\lambda_{10\text{h}} = 2.78\text{ calls/s}$, $C_{\text{min}} \approx 0.14$ concurrent tasks (a single worker handles it comfortably).
- **Live External LLM Mode** (assuming illustrative $\bar{W} = 2.5\text{ s}$):
  - At $\lambda_{10\text{h}} = 2.78\text{ calls/s}$: $C_{\text{min}} \approx 7$ concurrent async tasks.
  - At $12\text{ calls/s}$ stress: $C_{\text{min}} \approx 30$ concurrent async tasks (e.g., 2 worker replicas × `MAX_CONCURRENT_JOBS = 20` = 40 slots).
  - *Note:* External LLM rate limits (Requests/Min and Tokens/Min) cap effective live throughput; when TPM/RPM saturates, backpressure queues jobs in `outbox_events` (`PENDING`) rather than dropping calls.

### B. Database Connection Pool & Storage Sizing
- **Connections:** API (`pool_size = 10`, `max_overflow = 10`) + $M$ Workers (`pool_size = 5` each, e.g., 2 workers = 10) = ~30 total connections, well within PostgreSQL default `max_connections = 100`.
- **Daily Row Volume (`ASM-008`):** 100k calls + ~3.5M `conversation_turns` + ~100k–200k `evaluations`/`audit_events` ≈ ~1.5–3 GB/day uncompressed (~50–90 GB/month) — trivial for PostgreSQL 17 with leading `(tenant_id, ...)` indexes and optional monthly partitioning.

### C. Cost Formula (`NFR-024`, `ASM-015`, `ASM-016`)
$$\text{Daily LLM Cost} = N_{\text{ai\_calls}} \times \left( \frac{\bar{T}_{\text{in}}}{10^6} \cdot P_{\text{in}} + \frac{\bar{T}_{\text{out}}}{10^6} \cdot P_{\text{out}} \right)$$
Consolidating semantic rubrics into 1 call (`ASM-016`) vs. 20 separate calls reduces $N_{\text{ai\_calls}}$ by **20×** (from 2M LLM calls/day down to ≤100k LLM calls/day, or even fewer if deterministic pre-routing skips Track 2 where policy permits).

### D. Memory Bounds
Bounded by `MAX_PAYLOAD = 1 MB / 500 turns` (`ASM-009`) × `MAX_CONCURRENT_JOBS = 20` per worker → < 250 MB active heap per worker container.
