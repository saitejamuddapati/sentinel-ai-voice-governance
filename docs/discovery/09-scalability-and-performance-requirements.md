# 09 – Scalability and Performance Requirements

**Document Purpose:** Analyze Yubi's **100,000 daily calls** scale requirement (`YUBI-001`), separate daily volume from concurrency, document missing workload parameters, and establish a single consistent set of provisional engineering baselines.

---

## 1. Authoritative Baseline & Mathematical Arrival-Rate Analysis

Yubi explicitly mandates:
- **`YUBI-001`:** Continuous auditing at **100,000 daily calls**.
- **`YUBI-008`:** One documented command building and running end-to-end on sample evaluation data within **3 minutes (180 seconds)**.

All other numeric figures below are **provisional engineering assumptions (`ASM-*`)** requiring Yubi confirmation (`OQ-012`, `OQ-013`).

### Daily-to-Second Conversion
$$\text{24-Hour Uniform Mean Arrival Rate} = \frac{100{,}000 \text{ calls}}{86{,}400 \text{ s}} \approx \mathbf{1.16 \text{ calls/second}} \quad (\approx 69.4 \text{ calls/min}, \; 4{,}167 \text{ calls/hr})$$

$$\text{10-Hour Business-Day Distribution (`ASM-007`)} = \frac{100{,}000 \text{ calls}}{36{,}000 \text{ s}} \approx \mathbf{2.78 \text{ calls/second}}$$

### Why 100,000 Calls/Day ≠ 100,000 Simultaneous Calls
- **Daily volume is a cumulative throughput figure, not instantaneous concurrency.**
- **Illustrative Little's Law Calculation ($L = \lambda \cdot \bar{W}$):**
  - *Note:* Little's Law requires the **true arithmetic mean** service time $\bar{W}$—**never** the median (`P50`), because right-skewed LLM tail latencies make $\bar{W} > \text{P50}$.
  - Purely for illustration, if an audit pipeline experienced an arrival rate of $\lambda = 1.16\text{ calls/s}$ and a hypothetical **arithmetic mean** audit service time of $\bar{W} = 2.0\text{ s}$, mean in-flight audit concurrency would be $L \approx 2.32\text{ concurrent evaluations}$ (or $L \approx 5.56$ at a 10-hour mean of $\lambda = 2.78\text{ calls/s}$).
  - Because actual peak burst profiles and call-duration distributions are unknown (`OQ-012`, `OQ-013`), peak concurrency cannot be inferred from daily volume alone and must be bounded via stress scenarios (`ASM-007`, `ASM-020`).

---

## 2. Unknown Workload Parameters & Provisional Assumptions

| Missing Parameter (`OQ-012`, `OQ-013`) | Impact on SENTINEL | Provisional Engineering Assumption |
| :--- | :--- | :--- |
| **Average & P95 Call Duration / Turns** | Determines transcript size & token consumption. | **`ASM-008`:** Mean 3–5 min (~25–40 turns); P95 ~10 min (~80–120 turns). |
| **Maximum Synthetic Payload** | Drives validation limits (`413`), chunking, and worker RAM. | **`ASM-009`:** **500 turns / 1 MB** max payload (provisional). |
| **Daytime & Stress Arrival Rates** | Determines queue buffer depth & worker elasticity. | **`ASM-007`:** 10h distribution ≈ **2.78 calls/s**; **5×–10× daily-mean stress** ≈ **6–12 calls/s**. |
| **Short-Burst Stress Rate** | Tests transient campaign spike absorption & backpressure. | **`ASM-020`:** Separate short-burst stress scenario of **25 calls/s**. |
| **Normal-Load Queue-to-Completion SLA** | Sets async queue latency expectation (`completed_at - accepted_at`). | **`ASM-010`:** Normal-load queue-to-completion **P95 ≤ 30 seconds** (provisional). |
| **Active Voice Agents & Policies per Tenant** | Multiplies policy matching & evaluation fan-out. | **`ASM-019`:** **5–50 active voice agents**, **10–30 active policies** per tenant (provisional; resolves prior `ASM-011` collision). |
| **LLM Tokens & Fan-Out per Call** | Dominates AI inference latency and cost at 100k/day. | **`ASM-015` / `ASM-016`:** ~1,500–4,000 input + ~300–600 output tokens; consolidated policy rubrics rather than N separate LLM calls per policy. |

---

## 3. Five Separated Performance & Scale Targets

| Dimension | Authoritative vs. Assumption | Target / Definition |
| :--- | :--- | :--- |
| **1. Sample Application Execution (`NFR-001`)** | **`Yubi-Explicit` (`YUBI-008`)** | **≤ 180 seconds (3 minutes)** end-to-end via one documented command. |
| **2. Sustained Daily Processing (`NFR-004`)** | **`Yubi-Explicit` (`YUBI-001`)** + **`ASM-007`** | **100,000 calls/day** (~**1.16 calls/s** 24h mean; ~**2.78 calls/s** 10h business-day distribution). |
| **3. Stress & Burst Workload (`NFR-005`)** | **`Assumption` (`ASM-007`, `ASM-020`)** | **6–12 calls/s** (5×–10× daily-mean stress) and **25 calls/s** short-burst stress absorbed via queue buffering & backpressure with zero dropped calls (`TEST-009b`). |
| **4. Individual Audit Service Time (`NFR-002`, `NFR-003`)** | **`Assumption` (`ASM-012`, `ASM-013`)** | Track 1 deterministic: **P95 ≤ 50 ms**. Full hybrid audit (when contextual AI runs): **P50 ≤ 2.0 s, P95 ≤ 5.0 s, P99 ≤ 10.0 s**. |
| **5. Normal-Load Queue-to-Completion (`NFR-005`, `ASM-010`)** | **`Assumption` (`ASM-010`)** | Ingestion-to-terminal audit completion **P95 ≤ 30 seconds** under normal load. |

---

## 4. Provisional Benchmark Scenarios & Measurement Methodology

### Mandatory Separate Measurements (`TEST-009a`, `TEST-018`)
Every bounded capacity benchmark must report seven measurements independently:
1. **Ingestion throughput** (accepted calls/sec).
2. **Track 1 deterministic throughput** (calls/sec & P50/P95/P99).
3. **Track 2 contextual evaluator throughput** — explicitly distinguishing **mock/offline evaluator** benchmarks from **real external-provider** benchmarks. *(External LLM capacity must never be claimed from a mock/offline benchmark.)*
4. **Full end-to-end processing throughput** (ingestion → verdict → persistence).
5. **Queue completion latency** (`completed_at - accepted_at` P50/P95/P99).
6. **Provider rate limits and failures** (`429`, `5xx`, timeout counts, `COMPLETED_DEGRADED` rates).
7. **Token usage and estimated processing cost** (input/output tokens & estimated cost per 1k/100k calls).

All extrapolation from bounded runs to 100,000 calls/day must document explicit extrapolation assumptions (mean payload profile `ASM-008`, consolidated policy pass `ASM-016`, worker count, and whether Track 2 was offline/mocked or live) and prove 100% completion accounting of accepted calls (`INV-001`).

| Scenario | Workload Profile | Verification Goal |
| :--- | :--- | :--- |
| **BM-1: Challenge E2E Run (`TEST-003`)** | Sample dataset + small representative adversarial subset via single command. | Proves `NFR-001` (≤ 180 s) & 100% invariant pass rate (`TEST-004`). Full adversarial/regression suites execute separately. |
| **BM-2: Bounded 100k/Day Equivalent Capacity (`TEST-009a`, `MUST HAVE`)** | Reproducible bounded synthetic batch (e.g., 1,000–5,000 calls) reporting all 7 metrics above without requiring a 24-hour run. | Proves `NFR-004` sustained throughput ≥ **2.78 calls/s** (10h rate) & ≥ **1.16 calls/s** (24h mean), 100% completion of accepted records, & bounded RAM. |
| **BM-3: 5×–10× Stress & 25/s Short Burst (`TEST-009b`, `SHOULD HAVE`)** | **6–12 calls/s** sustained stress + **25 calls/s** short burst spike + extended `429`/`503` fault injection. | Verifies `NFR-005` backpressure, normal **P95 ≤ 30 s** recovery, & zero OOM/drops. |
| **BM-4: Adversarial & Payload Cap Stress** | Up to **500-turn / 1 MB** calls (`ASM-009`) + malformed inputs + Unicode/control-char edge cases. | Verifies `NFR-023` payload caps & `INV-009`/`INV-010` fail-closed resilience. |
