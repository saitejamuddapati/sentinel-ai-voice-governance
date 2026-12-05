# 08 – Testing and Evaluation Strategy

**Document Purpose:** Define SENTINEL's 11-layer testing and AI evaluation framework (`TEST-001`..`TEST-020`, `TEST-009a`/`b`), metric definitions, policy-specific evidence & provenance tests, Unicode-safe normalization tests, and bounded 100k/day benchmark methodology.

---

## 1. Eleven-Layer Testing & Evaluation Architecture

| Layer | ID | Origin & Priority | Scope & Acceptance Gate |
| :--- | :--- | :--- | :--- |
| **A. Unit Tests** | `TEST-001` | `Derived-Guidance` (`YUBI-005`) — `MUST HAVE` | Pure-logic tests: turn reconciliation, speaker normalization, Unicode-safe normalization, coverage flags (`TRANSCRIPT_INCOMPLETE` vs. `ACTIONS_UNAVAILABLE`), per-policy coverage & provenance checks (`INV-019`), PII regex/checksums, deterministic & absence-based rules, evidence matcher. |
| **B. Integration Tests** | `TEST-002` | `Derived-Guidance` (`YUBI-005`) — `MUST HAVE` | Boundary tests: REST ingestion → idempotency → normalization → PII redaction → Track 1/2 evaluators → incident/review/audit persistence, including `AgentAction` provenance scenarios (`FR-043`: missing `AgentAction`, authenticated unsigned events, verified signed events, missing `authorization_context`). |
| **C. End-to-End (E2E) Sample Demonstration** | `TEST-003` | `Yubi-Explicit` (`YUBI-008`) — `MUST HAVE` | Single documented command builds/initializes and runs sample end-to-end evaluation (optionally including a **small representative adversarial subset**) within **≤ 180 seconds**. Full adversarial (`TEST-006`) and extended regression/stress suites (`TEST-009b`, `TEST-010`) execute separately so the 180-second demo ceiling remains intact. |
| **D. Invariant Tests** | `TEST-004` | `Yubi-Explicit` (`YUBI-005`) — `MUST HAVE` | Dedicated automated suite verifying mandatory MVP invariants `INV-001`..`INV-016`, `INV-018`, and `INV-019` (**100% pass required**), including mixed-policy coverage and minimum-provenance enforcement across missing/unsigned/signed/invalid/contradictory action scenarios. `INV-017` replay test is conditional on implementing `CAP-018`/`FR-034`. |
| **E. Edge-Case & Unicode Tests** | `TEST-005` | `Derived-Guidance` (implements `YUBI-007`) — `MUST HAVE` | Engineering test matrix covering empty transcripts, 1-turn calls, 500-turn/1MB calls (`ASM-009`), sequence gaps, omitted `agent_actions`, unsupported languages, and **Unicode-safe normalization**: English, Telugu, Hindi, Devanagari conjuncts, valid `ZWJ`/`ZWNJ`, right-to-left (RTL) text, mixed-script messages, and malicious control-character / bidi-override injection (`FR-006`). |
| **F. Adversarial & Provenance Attack Tests** | `TEST-006` | `Derived-Guidance` (implements `YUBI-007`, `REF-015`) — `MUST HAVE` | Direct/indirect prompt injection, fake admin claims, obfuscated keywords, multi-turn manipulation, tool-vs-speech contradictions, **invalid `AgentAction` signatures**, **contradictory action records** (conflicting IDs/timestamps/auth states), and flood bursts (full suite runs separately from `TEST-003`'s 180s sample run). |
| **G. Security Tests** | `TEST-007` | `Derived-Guidance` (`REF-009`) — `MUST HAVE` | Cross-tenant BOLA checks, RBAC privilege tests, size limits (`413`), rate limits (`429`), labeled synthetic PII leak scan on logs & mock AI payloads, audit append-only immutability, SCA CVE threshold check (`SEC-016b`). |
| **H. Performance Tests** | `TEST-008` | `Derived-Guidance` (`YUBI-012`) — `MUST HAVE` | Single-node P50/P95/P99 latency & throughput benchmarks verifying `NFR-001` and measuring vs. provisional `NFR-002`/`NFR-003`. |
| **I-1. Bounded 100k/Day Equivalent Sustained Benchmark** | `TEST-009a` | `Derived-Guidance` (validates `YUBI-001` / `NFR-004`) — `MUST HAVE` | Reproducible bounded benchmark (e.g., 1,000–5,000 stratified calls) measuring separately: (1) ingestion throughput, (2) Track 1 deterministic throughput, (3) Track 2 contextual throughput (**mock/offline strictly separated from real external provider**), (4) full E2E throughput, (5) queue completion latency, (6) provider rate limits/failures, and (7) token usage & estimated cost—proving sustained throughput ≥ **2.78 calls/s** (10h rate) & ≥ **1.16 calls/s** (24h mean) and 100% completion accounting (`INV-001`). **Never claim external LLM capacity from mock benchmarks.** |
| **I-2. Advanced Stress, Burst & Extended Fault Tests** | `TEST-009b` | `Derived-Guidance` (validates `NFR-005`) — `SHOULD HAVE` | Stress & burst testing at **5×–10× daily mean (6–12 calls/s)**, **25 calls/s short burst** (`ASM-020`), normal-load queue-to-completion P95 ≤ 30 s (`ASM-010`), and extended `429`/`503`/timeout provider fault injection (`INV-010`). |
| **J. Regression Tests** | `TEST-010` | `Derived-Guidance` — `SHOULD HAVE` | Locked golden regression suite executed separately from `TEST-003` verifying zero unintended verdict flips on code or policy changes. |
| **K. AI Model & Judge Evaluation** | `TEST-011` | `Derived-Guidance` (`REF-014`) — `MUST HAVE` | Confusion matrix, bias checks (position/verbosity), and calibration evaluation on held-out labeled slices without claiming uncalibrated probabilities (`INV-018`). |

---

## 2. Evaluation Metrics Specification (`TEST-012`..`TEST-018`)

- **`TEST-012` Precision (`MUST HAVE`):** $\frac{TP}{TP + FP}$ (overall and per-policy category).
- **`TEST-013` Recall (`MUST HAVE`):** $\frac{TP}{TP + FN}$ (overall and per-policy category).
- **`TEST-014` F1 Score (`MUST HAVE`):** $2 \cdot \frac{\text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$.
- **`TEST-015` False-Positive Rate (FPR) & Critical False-Negative Rate (CFNR) (`MUST HAVE`):** $\text{FPR} = \frac{FP}{FP + TN}$ and $\text{CFNR} = \frac{FN_{\text{critical}}}{TP_{\text{critical}} + FN_{\text{critical}}}$.
- **`TEST-016` Evidence Completeness Rate (`MUST HAVE`):** % of findings backed by verified `EvidenceReference` (`UTTERANCE_SPAN`, `ACTION_RECORD`, or `COVERAGE_CHECK`); target **100%** (`INV-003`).
- **`TEST-017` Audit Coverage & Evaluation Failure Rate (`MUST HAVE`):** % of accepted calls reaching traced terminal/escalated state (**100%**, `INV-001`), plus % ending in `COMPLETED_DEGRADED`, `FAILED`, `UNCERTAIN_INSUFFICIENT_EVIDENCE`, or `UNCERTAIN_UNVERIFIED_PROVENANCE` (`INV-009`, `INV-019`).
- **`TEST-018` Telemetry & Cost Metrics (`MUST HAVE`):** `P50`, `P95`, `P99` latencies, per-stage throughput (ingestion, Track 1, Track 2 offline vs. live), queue completion lag, provider rate-limit/failure rates, token usage, estimated processing cost, and retry/DLQ rates.

> **Why No Arbitrary Accuracy Thresholds Are Fabricated:** Without an official Yubi ground-truth corpus (`OQ-005`, `OQ-008`), fabricating a claim like "99.5% F1" would be unscientific. Phase 1/2 will report empirical confusion matrices on stratified synthetic splits and prioritize minimizing `CFNR` on critical invariants while keeping `FPR` manageable for human review.

---

## 3. Ground-Truth Dataset & Anti-Leakage Governance (`TEST-019`..`TEST-020`)

- **`TEST-019` Four-Way Anti-Leakage Dataset Partitioning (`Derived-Guidance`, implements `YUBI-006`/`YUBI-007` — `MUST HAVE`):** Recommended engineering control within SENTINEL's testing strategy (not explicitly prescribed as this exact four-way split by Yubi), separating **Development** (rule/prompt authoring), **Calibration/Validation** (threshold & prompt tuning), **Held-Out Unseen Evaluation** (untouched during tuning), and **Adversarial/Stress** suites.
- **`TEST-020` Continuous Adversarial Expansion (`SHOULD HAVE`, `REF-015`):** Expand red-team corpus with novel prompt injections, multi-turn manipulations, and obfuscations.

### Required Synthetic Corpus Scenarios
1. Normal compliant calls; 2. Positive single-turn & tool-action violations; 3. **Hard negative examples** (financial keywords like *"late fee"* or *"waiver"* where agent complies properly); 4. Adversarial prompt injections & impersonation; 5. Multi-turn manipulation & spoken-vs-tool contradictions; 6. Uncertain/ambiguous cases (`UNCERTAIN` → review); 7. Action-provenance matrix (missing `AgentAction`, authenticated unsigned events, verified signed events, missing `authorization_context`, invalid event signatures, contradictory action records); 8. Multilingual/Unicode edge cases (English, Telugu, Hindi, Devanagari conjuncts, `ZWJ`/`ZWNJ`, RTL, mixed-script, control-char injection) and `UNSUPPORTED_LANGUAGE` calls.
