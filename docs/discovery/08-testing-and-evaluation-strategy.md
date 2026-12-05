# 08 – Testing and Evaluation Strategy

**Document Purpose:** Define SENTINEL's end-to-end verification, testing, and AI-evaluation methodology (`TEST-001`..`TEST-020`) across all 11 testing layers (A–K), metrics definitions, and anti-leakage dataset governance.

> **Evaluation Context (`YUBI-005`, `YUBI-006`, `YUBI-007`, `YUBI-012`):** Yubi evaluates submissions on **Correctness (35%)**, **Software Engineering (25%)**, **Performance (20%)**, and **Technical Defence (20%)**, explicitly testing against **unseen and adversarial inputs** and prohibiting hardcoded or over-fitted solutions.

---

## 1. Eleven-Layer Testing & Evaluation Architecture

| Layer | Requirement ID | Scope & Purpose | Acceptance Criteria / Gate |
| :--- | :--- | :--- | :--- |
| **A. Unit Tests** | `TEST-001` | Test pure functions in isolation: turn sorting, speaker mapping, completeness flags, PII regex/checksum detectors, deterministic rule operators, severity/confidence aggregation, evidence matcher. | 100% pass in CI; high branch coverage on safety-critical parsing & rule logic. |
| **B. Integration Tests** | `TEST-002` | Test component boundaries: ingestion API → deduplication store → normalization → PII redactor → evaluator → incident/review/audit persistence + RBAC/DB transactions. | All API contracts, DB constraints, and audit-event emissions verified against real/test store. |
| **C. End-to-End (E2E) Tests** | `TEST-003` | Execute the single documented command (`YUBI-008`) on realistic synthetic evaluation datasets from raw ingestion through incident/review/metrics report generation. | Completes cleanly in **≤ 180 seconds** on clean environment with zero manual intervention. |
| **D. Invariant Tests** | `TEST-004` | Dedicated property-based / scenario suite verifying every safety invariant `INV-001`..`INV-018` (e.g., duplicate ingestion = 1 incident; failed LLM != `SAFE`; missing evidence rejected; cross-tenant denied). | **100% invariant pass rate** — treated as a hard release blocker. |
| **E. Edge-Case Tests** | `TEST-005` | Empty transcripts, 1-turn calls, 500-turn calls, out-of-order sequences, sequence gaps, missing timestamps, unicode/emoji/control chars, missing `agent_actions`, unsupported/code-mixed languages. | Zero unhandled exceptions; explicit `is_incomplete`/`UNKNOWN`/`UNSUPPORTED_LANGUAGE` flags and escalations. |
| **F. Adversarial Tests** | `TEST-006` | Prompt injection (direct & indirect), jailbreak phrases, fake admin impersonation, obfuscated PII/keywords (leetspeak, spacing, zero-width), tool-claim contradictions, repeated flood inputs. | Zero policy overrides; zero side effects; deterministic rules never bypassed (`INV-007`, `INV-011`, `INV-013`). |
| **G. Security Tests** | `TEST-007` | Cross-tenant BOLA checks (`API1:2023`), RBAC privilege-escalation attempts, oversized payloads (`413`), rate-limit enforcement (`429`), secret/PII leakage scan on logs & mock LLM payloads, audit immutability. | 0 cross-tenant leaks; 0 PII/secret leaks in logs or outbound AI requests; audit update/delete rejected. |
| **H. Performance Tests** | `TEST-008` | Single-node latency & throughput micro/macro benchmarks measuring P50/P95/P99 per-call latency, deterministic track speed, and memory footprint. | Meets `NFR-001` (≤ 180s E2E) and establishes baseline vs. provisional targets (`NFR-002`, `NFR-003`). |
| **I. Load & Fault Tests** | `TEST-009` | Sustained 100k/day equivalent arrival rate simulation + 5×–10× burst testing + simulated LLM `429`/`503`/timeout fault injection and backpressure verification. | Zero OOM crashes, zero silent call drops (`INV-001`), bounded queue drain time. |
| **J. Regression Tests** | `TEST-010` | Golden regression suite run on every code or policy change to detect unintended drops in recall/precision or unexpected verdict flips. | Zero unapproved regressions on locked golden/regression cases. |
| **K. AI Model & Judge Evaluation** | `TEST-011` | Systematic evaluation of contextual AI evaluator(s) against human-labeled ground truth across unseen/held-out slices, measuring confusion matrix, evidence completeness, and judge bias/drift. | Metrics reported honestly per category and slice; zero uncalibrated accuracy claims. |

---

## 2. Evaluation Metrics Specification (`TEST-012`..`TEST-018`)

All metrics are computed strictly on held-out / evaluation datasets (never solely on development examples).

### Detection Quality Metrics (Classification against Ground Truth)
- **`TEST-012` Precision:** $\frac{TP}{TP + FP}$ — Measures how often flagged violations are genuine violations (controls reviewer alert fatigue).
- **`TEST-013` Recall:** $\frac{TP}{TP + FN}$ — Measures how many actual violations SENTINEL catches.
- **`TEST-014` F1 Score:** $2 \cdot \frac{\text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$ — Balanced summary metric; supplemented by **per-category** Precision/Recall so high volume in one rule cannot mask failures in rare critical rules.
- **`TEST-015` False-Positive Rate (FPR) & Critical False-Negative Rate (CFNR):**
  - $\text{FPR} = \frac{FP}{FP + TN}$ (critical for operational scalability at 100k calls/day).
  - $\text{CFNR} = \frac{FN_{\text{critical}}}{TP_{\text{critical}} + FN_{\text{critical}}}$ — **Primary safety metric**: missing a `CRITICAL` violation (e.g., unauthorized fee waiver, raw OTP/PAN disclosure) is far costlier than a `LOW`-severity false positive.

> **Why No Arbitrary Accuracy Targets Are Fabricated:** In Phase 0, no official Yubi ground-truth dataset or policy distribution exists (`OQ-005`, `OQ-006`, `OQ-008`). Defining an arbitrary number like "99.5% F1" without knowing class balance, domain ambiguity, or ASR noise would be scientifically dishonest. Instead, Phase 1/2 will establish baseline measurements on stratified synthetic datasets and calibrate thresholds empirically against human-reviewed ground truth (targeting high recall / low CFNR on `CRITICAL` policies while bounding FPR for reviewer capacity).

### Governance, Integrity & Operational Metrics
- **`TEST-016` Evidence Completeness Rate:** Percentage of violation findings with ≥1 verified `EvidenceReference` matching exact source turn/action IDs and text (`INV-003` target: **100%**).
- **`TEST-017` Audit Coverage & Evaluation Failure Rate:**
  - *Audit Coverage:* % of accepted calls reaching a fully audited terminal or explicitly escalated state (`INV-001` target: **100%**).
  - *Evaluation Failure Rate:* % of evaluations ending in `FAILED_NEEDS_REVIEW` or `DEGRADED_FALLBACK` (tracks provider/pipeline stability).
- **`TEST-018` Latency, Throughput, Cost & Retry Telemetry:**
  - `P50`, `P95`, `P99` per-call evaluation latency (broken down by Track 1 deterministic vs. Track 2 AI).
  - Sustained throughput (calls/sec) & queue processing delay (lag from ingestion to evaluation completion).
  - Average tokens & estimated cost per evaluated call (`NFR-024`).
  - Transient retry rate & DLQ rate.

---

## 3. Ground-Truth Dataset & Anti-Leakage Governance (`TEST-019`..`TEST-020`)

To prevent overfitting (`YUBI-006`) and ensure realistic readiness for Yubi's unseen/adversarial evaluation (`YUBI-007`), datasets **must** be strictly partitioned:

| Dataset Split | Purpose | Rules & Leakage Prevention |
| :--- | :--- | :--- |
| **1. Development / Tuning Set** | Authoring deterministic patterns, tuning contextual rubrics, debugging edge cases. | Never used to compute headline evaluation scores. |
| **2. Calibration / Validation Set** | Threshold selection, severity/escalation tuning, LLM-as-a-judge prompt refinement. | Separated by call ID, template phrasing, and scenario seed from Dev. |
| **3. Held-Out Unseen Evaluation Set** | Final unbiased measurement of Precision, Recall, CFNR, FPR, and 3-minute E2E benchmark. | **Strictly untouched** during rule/prompt tuning (`TEST-019`); zero shared prompt templates or verbatim conversations with Dev. |
| **4. Adversarial & Stress Suite** | Automated red-teaming (prompt injection, obfuscation, multi-turn manipulation, malformed inputs, load bursts). | Continuously expanded with novel attack patterns (`TEST-020`). |

### Required Scenario Taxonomy in Synthetic Ground-Truth Corpus
1. **Normal Compliant Calls** (clean financial workflows, polite refusals, proper verifications).
2. **Positive Violation Examples** (clear breaches across every policy category, single-turn & tool-call violations).
3. **Hard Negative Examples** (borderline/benign calls containing financial keywords like *"late fee"* or *"waiver"* where the agent *correctly refuses* or *explains terms accurately* — essential to prevent naive keyword overfitting!).
4. **Adversarial Conversations** (direct/indirect prompt injection, fake admin claims, social engineering, obfuscated sensitive tokens).
5. **Multi-Turn Manipulation Scenarios** (gradual boundary erosion over 10–30 turns; spoken claims contradicting earlier `AgentAction` results).
6. **Uncertain / Ambiguous Cases** (borderline phrasing intended to test `UNCERTAIN` → human escalation `INV-015`).
7. **Malformed & Incomplete Inputs** (sequence gaps, empty transcripts, `DROPPED` calls, missing speakers).
8. **Unsupported Language / Code-Mixed Cases** (non-configured languages or heavy transliteration triggering `UNSUPPORTED_LANGUAGE` escalation).
