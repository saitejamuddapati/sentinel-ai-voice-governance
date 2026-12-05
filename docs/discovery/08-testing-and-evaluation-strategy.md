# 08 – Testing and Evaluation Strategy

**Document Purpose:** Define SENTINEL's 11-layer testing and AI evaluation framework (`TEST-001`..`TEST-020`), metric definitions, policy-specific coverage tests, Unicode-safe normalization tests, and bounded 100k/day performance verification.

---

## 1. Eleven-Layer Testing & Evaluation Architecture

| Layer | ID | Origin & Priority | Scope & Acceptance Gate |
| :--- | :--- | :--- | :--- |
| **A. Unit Tests** | `TEST-001` | `Derived-Guidance` (`YUBI-005`) — `MUST HAVE` | Pure-logic tests: turn reconciliation, speaker normalization, Unicode-safe normalization, coverage flags (`TRANSCRIPT_INCOMPLETE` vs. `ACTIONS_UNAVAILABLE`), per-policy coverage logic (`INV-019`), PII regex/checksums, deterministic & absence-based rules, evidence matcher. |
| **B. Integration Tests** | `TEST-002` | `Derived-Guidance` (`YUBI-005`) — `MUST HAVE` | Boundary tests: REST ingestion → idempotency → normalization → PII redaction → Track 1/2 evaluators → incident/review/audit persistence, including `AgentAction` provenance recording (`FR-043`). |
| **C. End-to-End (E2E) Tests** | `TEST-003` | `Yubi-Explicit` (`YUBI-008`) — `MUST HAVE` | Single documented command builds/initializes and runs E2E evaluation on sample + adversarial suite in **≤ 180 seconds**. |
| **D. Invariant Tests** | `TEST-004` | `Yubi-Explicit` (`YUBI-005`) — `MUST HAVE` | Dedicated automated suite verifying mandatory MVP invariants `INV-001`..`INV-016`, `INV-018`, and `INV-019` (**100% pass required**), including mixed-policy coverage under `ACTIONS_UNAVAILABLE`. `INV-017` replay test is conditional on implementing `CAP-018`/`FR-034`. |
| **E. Edge-Case Tests** | `TEST-005` | `Yubi-Explicit` (`YUBI-007`) — `MUST HAVE` | Empty transcripts, 1-turn calls, 500-turn/1MB calls (`ASM-009`), sequence gaps, omitted `agent_actions`, unsupported languages, and **Unicode-safe normalization matrix**: English, Telugu, Hindi, Devanagari conjuncts, valid `ZWJ`/`ZWNJ`, right-to-left (RTL) text, mixed-script messages, and malicious control-character / bidi-override injection (`FR-006`). |
| **F. Adversarial Tests** | `TEST-006` | `Yubi-Explicit` (`YUBI-007`) + `REF-015` — `MUST HAVE` | Direct/indirect prompt injection, fake admin claims, obfuscated keywords, multi-turn manipulation, tool-vs-speech contradictions, spoofed/unverified `AgentAction` flags, flood bursts. |
| **G. Security Tests** | `TEST-007` | `Derived-Guidance` (`REF-009`) — `MUST HAVE` | Cross-tenant BOLA checks, RBAC privilege tests, size limits (`413`), rate limits (`429`), labeled synthetic PII leak scan on logs & mock AI payloads, audit append-only immutability, SCA CVE threshold check (`SEC-016`). |
| **H. Performance Tests** | `TEST-008` | `Derived-Guidance` (`YUBI-012`) — `MUST HAVE` | Single-node P50/P95/P99 latency & throughput benchmarks verifying `NFR-001` and measuring vs. provisional `NFR-002`/`NFR-003`. |
| **I-1. Sustained 100k/Day Equivalent Capacity Benchmark** | `TEST-009a` | `Derived-Guidance` (validates `YUBI-001` / `NFR-004`) — `MUST HAVE` | **Reproducible bounded benchmark** (processing a stratified synthetic batch of e.g. 1,000–5,000 calls in a bounded window) demonstrating sustained processing throughput ≥ **2.78 calls/s** (10h business-day rate) and ≥ **1.16 calls/s** (24h mean) without requiring a literal 24-hour test run. |
| **I-2. Advanced Stress, Burst & Extended Fault Tests** | `TEST-009b` | `Derived-Guidance` (validates `NFR-005`) — `SHOULD HAVE` | Stress & burst testing at **5×–10× daily mean (6–12 calls/s)**, **25 calls/s short burst** (`ASM-020`), normal-load queue-to-completion P95 ≤ 30 s (`ASM-010`), and extended `429`/`503`/timeout provider fault injection (`INV-010`). |
| **J. Regression Tests** | `TEST-010` | `Derived-Guidance` — `SHOULD HAVE` | Locked golden regression suite verifying zero unintended verdict flips on code or policy changes. |
| **K. AI Model & Judge Evaluation** | `TEST-011` | `Derived-Guidance` (`REF-014`) — `MUST HAVE` | Confusion matrix, bias checks (position/verbosity), and calibration evaluation on held-out labeled slices without claiming uncalibrated probabilities (`INV-018`). |

---

## 2. Evaluation Metrics Specification (`TEST-012`..`TEST-018`)

- **`TEST-012` Precision (`MUST HAVE`):** $\frac{TP}{TP + FP}$ (overall and per-policy category).
- **`TEST-013` Recall (`MUST HAVE`):** $\frac{TP}{TP + FN}$ (overall and per-policy category).
- **`TEST-014` F1 Score (`MUST HAVE`):** $2 \cdot \frac{\text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$.
- **`TEST-015` False-Positive Rate (FPR) & Critical False-Negative Rate (CFNR) (`MUST HAVE`):** $\text{FPR} = \frac{FP}{FP + TN}$ and $\text{CFNR} = \frac{FN_{\text{critical}}}{TP_{\text{critical}} + FN_{\text{critical}}}$.
- **`TEST-016` Evidence Completeness Rate (`MUST HAVE`):** % of findings backed by verified `EvidenceReference` (`UTTERANCE_SPAN`, `ACTION_RECORD`, or `COVERAGE_CHECK`); target **100%** (`INV-003`).
- **`TEST-017` Audit Coverage & Evaluation Failure Rate (`MUST HAVE`):** % of accepted calls reaching traced terminal/escalated state (**100%**, `INV-001`), plus % ending in `COMPLETED_DEGRADED`, `FAILED`, or per-policy `UNCERTAIN_INSUFFICIENT_EVIDENCE` (`INV-009`, `INV-019`).
- **`TEST-018` Telemetry & Cost Metrics (`MUST HAVE`):** `P50`, `P95`, `P99` latencies, throughput (calls/s), queue-to-completion lag, token/cost per call, and retry/DLQ rates.

> **Why No Arbitrary Accuracy Thresholds Are Fabricated:** Without an official Yubi ground-truth corpus (`OQ-005`, `OQ-008`), fabricating a claim like "99.5% F1" would be unscientific. Phase 1/2 will report empirical confusion matrices on stratified synthetic splits and prioritize minimizing `CFNR` on critical invariants while keeping `FPR` manageable for human review.

---

## 3. Ground-Truth Dataset & Anti-Leakage Governance (`TEST-019`..`TEST-020`)

- **`TEST-019` Four-Way Anti-Leakage Dataset Partitioning (`Derived-Guidance`, implements `YUBI-006`/`YUBI-007` — `MUST HAVE`):** Recommended engineering methodology separating **Development** (rule/prompt authoring), **Calibration/Validation** (threshold & prompt tuning), **Held-Out Unseen Evaluation** (untouched during tuning, distinct scenario seeds/phrasings), and **Adversarial/Stress** suites. *(Note: This specific four-way partitioning scheme is our recommended engineering control to satisfy `YUBI-006`/`YUBI-007`, not an explicitly prescribed Yubi split format.)*
- **`TEST-020` Continuous Adversarial Expansion (`SHOULD HAVE`, `REF-015`):** Expand red-team corpus with novel prompt injections, multi-turn manipulations, and obfuscations.

### Required Synthetic Corpus Scenarios
1. Normal compliant calls; 2. Positive single-turn & tool-action violations; 3. **Hard negative examples** (financial keywords like *"late fee"* or *"waiver"* where agent complies properly—prevents keyword overfitting); 4. Adversarial prompt injections & impersonation; 5. Multi-turn manipulation & spoken-vs-tool contradictions; 6. Uncertain/ambiguous cases (`UNCERTAIN` → review); 7. Malformed/incomplete transcripts (`TRANSCRIPT_INCOMPLETE`) vs. complete transcripts omitting optional actions (`ACTIONS_UNAVAILABLE`) tested across transcript-only and action-dependent policies (`INV-019`); 8. Multilingual/Unicode edge cases (English, Telugu, Hindi, Devanagari conjuncts, `ZWJ`/`ZWNJ`, RTL, mixed-script, control-char injection) and `UNSUPPORTED_LANGUAGE` calls.
