# 09 – Scalability and Performance Requirements

**Document Purpose:** Rigorously analyze Yubi's **100,000 daily calls** scale requirement (`YUBI-001`), separate average arrival rates from peak concurrency, document missing upstream workload parameters, and define five distinct benchmark categories.

---

## 1. Interpreting the 100,000 Daily Calls Target

Yubi specifies:
> *"continuously audit autonomous voice agents operating at a scale of 100,000 daily calls against policy violations and safety breaches."*

### Mathematical Arrival-Rate Baseline
$$\text{Average Arrival Rate} = \frac{100{,}000 \text{ calls}}{86{,}400 \text{ seconds/day}} \approx \mathbf{1.157 \text{ calls/second}} \approx \mathbf{69.4 \text{ calls/minute}} \approx \mathbf{4{,}167 \text{ calls/hour}}$$

### Critical Architectural Distinction
**100,000 calls per day does NOT mean 100,000 simultaneous calls.**
- Even if calls occurred simultaneously in an extreme burst, concurrency depends on **call duration** (for live telephony) or **post-call audit processing time** (for SENTINEL's evaluation pipeline).
- By **Little's Law** ($L = \lambda \cdot W$):
  - For post-call auditing at average arrival rate $\lambda = 1.16\text{ calls/s}$ and provisional average audit processing time $W = 2\text{ s}$, mean in-flight audit concurrency is only **$L \approx 2.3$ concurrent evaluations**.
  - However, real financial call centers (e.g., collections, EMI reminders, customer support in India `9:00 AM – 7:00 PM` IST) do **not** distribute traffic uniformly over 24 hours; traffic clusters in daytime peaks and campaign waves.
  - Because actual peak burst factors and arrival curves are **unknown** (`OQ-012`), peak concurrency **cannot** be inferred solely from the 100,000/day number and must be parameterized via provisional scenarios (`ASM-007`).

---

## 2. Unknown Workload Parameters Requiring Validation

The following parameters materially affect compute sizing, queue depth, token cost, and database throughput, and are currently **unknown** (`OQ-012`, `OQ-013`):

| Missing Parameter | Why It Matters | Provisional Working Assumption (`ASM-*`) |
| :--- | :--- | :--- |
| **Average & P95 Call Duration** | Determines transcript length and token volume per call. | `ASM-008`: Mean 3–5 min (~20–40 turns); P95 ~10 min (~80–120 turns). |
| **Maximum Transcript Size** | Drives request-size limits, chunking boundaries, and memory caps. | `ASM-009`: Hard cap e.g. 500 turns / 256 KB–1 MB text per call payload. |
| **Average Turns per Call** | Impacts per-turn normalization, PII scanning, and evidence indexing cost. | `ASM-008`: ~25–30 turns mean. |
| **Peak Arrival Rate / Burst Multiplier** | Determines worker pool elasticity and queue buffer capacity. | `ASM-007`: Daytime concentration + campaign bursts = **5× to 10×** daily mean (**~6 to 12 calls/s** sustained peak; short bursts up to **25 calls/s**). |
| **Required Audit Completion SLA** | Determines whether synchronous/near-real-time SLAs or async post-call SLAs apply. | `ASM-010`: Async post-call audit completion within ≤ 30–60 s under normal load (`OQ-002`, `OQ-003`). |
| **Number of Active Voice Agents & Policies** | Multiplies policy applicability matching and rule evaluations per call. | `ASM-011`: 5–50 active voice agents, 10–30 active policies per tenant. |
| **LLM Tokens per Call** | Dominates AI inference latency and variable cost at 100k calls/day. | `ASM-015`: ~1,500–4,000 input tokens + ~300–600 output tokens per LLM-evaluated call. |
| **Policy Evaluations per Call (Fan-Out)** | Evaluating 20 policies in 20 separate LLM calls (2M LLM calls/day) vs. bundled policy rubric or deterministic pre-filter (100k or fewer LLM calls/day) changes cost/latency by 20×. | `ASM-016`: **Tiered Hybrid Execution** — all deterministic rules run on 100% of calls; contextual AI runs in consolidated rubric batches (or selectively/completely per policy tier) to avoid 20× fan-out explosion. |

---

## 3. Five Separated Performance & Scale Targets

To avoid conflating local demo speed with enterprise daily capacity, SENTINEL separates five distinct performance dimensions:

| Dimension | Authoritative vs. Provisional | Target / Definition | Measurement Method |
| :--- | :--- | :--- | :--- |
| **1. Sample Application Execution Target** | **`Yubi-Explicit` (`YUBI-008`)** | **≤ 180 seconds (3 minutes)** for one documented command to build/initialize and run SENTINEL end-to-end on the sample evaluation dataset. | Clean-environment wall-clock timer (`NFR-001`). |
| **2. Sustained Daily Processing Capacity** | **`Yubi-Explicit` (`YUBI-001`)** | **100,000 calls/day** (**~1.16 calls/sec** 24h mean; **~2.78 calls/sec** if concentrated in a 10-hour business day). | Sustained worker-pool throughput benchmark over synthetic stream (`NFR-004`). |
| **3. Peak Workload Capacity** | **`Assumption` (`ASM-007`)** | **10–25 calls/sec** burst ingestion absorbed via durable queue buffering & backpressure with zero dropped calls and bounded queue drain. | Burst load test (`NFR-005`, `TEST-009`). |
| **4. Individual Audit Latency (Service Time)** | **`Assumption` (`ASM-012`, `ASM-013`)** | Track 1 (Normalization + PII + Deterministic): **P95 ≤ 50 ms**. Full Hybrid Audit (including Contextual AI): **P50 ≤ 2.0 s, P95 ≤ 5.0 s, P99 ≤ 10.0 s**. | Per-call span timing via OpenTelemetry (`NFR-002`, `NFR-003`). |
| **5. Full Evaluation Completion Time (End-to-End Queue + Processing)** | **`Assumption` (`ASM-010`)** | Time from ingestion receipt (`accepted_at`) to terminal/review-queued status (`completed_at`): **P95 ≤ 30 s** under normal load; graceful queue drain during 10× burst. | End-to-end timestamp delta (`completed_at - accepted_at`). |

---

## 4. Provisional Benchmark Scenarios (For Phase 1/2 Verification)

| Scenario | Workload Profile | Purpose |
| :--- | :--- | :--- |
| **BM-1: Challenge E2E Run** | Sample + adversarial evaluation batch (e.g., 100–500 calls) executed via one documented command. | Verifies `YUBI-008` (≤ 3 minutes) + invariant compliance (`TEST-003`). |
| **BM-2: 10-Hour Business Day Steady State** | 100,000 calls compressed into 10h (~2.78 calls/sec) simulated across deterministic + mocked/tiered AI workers. | Verifies sustained throughput, DB write contention, and memory stability (`NFR-004`). |
| **BM-3: Campaign Burst Spike** | 25 calls/sec burst for 5 minutes (7,500 calls) followed by recovery to baseline. | Verifies backpressure, rate limiting (`429` if exceeded), and queue drain without OOM (`NFR-005`, `NFR-023`). |
| **BM-4: Adversarial Long-Transcript Stress** | Mixed 150-turn transcripts + malformed/oversized payloads + provider 429/503 faults. | Verifies chunking latency, token-budget caps, and `INV-009`/`INV-010` resilience. |

*(All `ASM-*` numeric baselines above are working engineering assumptions and will be recalibrated once Yubi clarifies `OQ-002`, `OQ-012`, and `OQ-013`.)*
