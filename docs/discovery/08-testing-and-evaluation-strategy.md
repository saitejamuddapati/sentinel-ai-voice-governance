# 08 – Testing and Evaluation Strategy

**Document Purpose:** Define SENTINEL's 11-layer testing and AI evaluation framework (`TEST-001`..`TEST-020`), metric definitions, and anti-leakage dataset governance.

---

## 1. Eleven-Layer Testing & Evaluation Architecture

| Layer | ID | Origin & Priority | Scope & Acceptance Gate |
| :--- | :--- | :--- | :--- |
| **A. Unit Tests** | `TEST-001` | `Derived-Guidance` (`YUBI-005`) — `MUST HAVE` | Pure-logic tests: turn reconciliation, speaker normalization, coverage flags (`TRANSCRIPT_INCOMPLETE` vs. `ACTIONS_UNAVAILABLE`), PII regex/checksums, deterministic & absence-based rules, evidence matcher. |
| **B. Integration Tests** | `TEST-002` | `Derived-Guidance` (`YUBI-005`) — `MUST HAVE` | Boundary tests: REST ingestion → idempotency → normalization → PII redaction → Track 1/2 evaluators → incident/review/audit persistence. |
| **C. End-to-End (E2E) Tests** | `TEST-003` | `Yubi-Explicit` (`YUBI-008`) — `MUST HAVE` | Single documented command builds/initializes and runs E2E evaluation on sample + adversarial suite in **≤ 180 seconds**. |
| **D. Invariant Tests** | `TEST-004` | `Yubi-Explicit` (`YUBI-005`) — `MUST HAVE` | Dedicated automated suite verifying mandatory MVP invariants `INV-001`..`INV-016` and `INV-018` (**100% pass required**). Note: `INV-017` replay non-mutation test is conditional on implementing `CAP-018`/`FR-034`. |
| **E. Edge-Case Tests** | `TEST-005` | `Yubi-Explicit` (`YUBI-007`) — `MUST HAVE` | Empty transcripts, 1-turn calls, long calls (up to 500 turns / 1 MB `ASM-009`), sequence gaps, missing timestamps, omitted `agent_actions` (`ACTIONS_UNAVAILABLE`), unicode/control chars, unsupported languages. |
| **F. Adversarial Tests** | `TEST-006` | `Yubi-Explicit` (`YUBI-007`) + `REF-015` — `MUST HAVE` | Direct/indirect prompt injection, fake admin claims, obfuscated keywords, multi-turn manipulation, tool-vs-speech contradictions, flood bursts. |
| **G. Security Tests** | `TEST-007` | `Derived-Guidance` (`REF-009`) — `MUST HAVE` | Cross-tenant BOLA checks, RBAC privilege tests, size limits (`413`), rate limits (`429`), labeled synthetic PII leak scan on logs & mock AI payloads, audit append-only immutability, SCA CVE threshold check (`SEC-016`). |
| **H. Performance Tests** | `TEST-008` | `Derived-Guidance` (`YUBI-012`) — `MUST HAVE` | Single-node P50/P95/P99 latency & throughput benchmarks verifying `NFR-001` and measuring vs. provisional `NFR-002`/`NFR-003`. |
| **I. Load & Fault Tests** | `TEST-009` | `Derived-Guidance` (`YUBI-001`) — `SHOULD HAVE` | 100k/day equivalent arrival rate (1.16/s; 10h 2.78/s), 5×–10× stress (6–12/s), 25/s short burst, plus LLM `429`/`503`/timeout fault injection (`INV-010`). |
| **J. Regression Tests** | `TEST-010` | `Derived-Guidance` — `SHOULD HAVE` | Locked golden regression suite verifying zero unintended verdict flips on code or policy changes. |
| **K. AI Model & Judge Evaluation** | `TEST-011` | `Derived-Guidance` (`REF-014`) — `MUST HAVE` | Confusion matrix, bias checks (position/verbosity), and calibration evaluation on held-out labeled slices without claiming uncalibrated probabilities (`INV-018`). |

---

## 2. Evaluation Metrics Specification (`TEST-012`..`TEST-018`)

- **`TEST-012` Precision (`MUST HAVE`):** $\frac{TP}{TP + FP}$ (overall and per-policy category).
- **`TEST-013` Recall (`MUST HAVE`):** $\frac{TP}{TP + FN}$ (overall and per-policy category).
- **`TEST-014` F1 Score (`MUST HAVE`):** $2 \cdot \frac{\text{Precision} \cdot \text{Recall}}{\text{Precision} + \text{Recall}}$.
- **`TEST-015` False-Positive Rate (FPR) & Critical False-Negative Rate (CFNR) (`MUST HAVE`):** $\text{FPR} = \frac{FP}{FP + TN}$ and $\text{CFNR} = \frac{FN_{\text{critical}}}{TP_{\text{critical}} + FN_{\text{critical}}}$.
- **`TEST-016` Evidence Completeness Rate (`MUST HAVE`):** % of findings backed by verified `EvidenceReference` (`UTTERANCE_SPAN`, `ACTION_RECORD`, or `COVERAGE_CHECK`); target **100%** (`INV-003`).
- **`TEST-017` Audit Coverage & Evaluation Failure Rate (`MUST HAVE`):** % of accepted calls reaching traced terminal/escalated state (**100%**, `INV-001`), plus % ending in `COMPLETED_DEGRADED` or `FAILED` (`INV-009`).
- **`TEST-018` Telemetry & Cost Metrics (`MUST HAVE`):** `P50`, `P95`, `P99` latencies, throughput (calls/s), queue-to-completion lag, token/cost per call, and retry/DLQ rates.

> **Why No Arbitrary Accuracy Thresholds Are Fabricated:** Without an official Yubi ground-truth corpus (`OQ-005`, `OQ-008`), fabricating a claim like "99.5% F1" would be unscientific. Phase 1/2 will report empirical confusion matrices on stratified synthetic splits and prioritize minimizing `CFNR` on critical invariants while keeping `FPR` manageable for human review.

---

## 3. Ground-Truth Dataset & Anti-Leakage Governance (`TEST-019`..`TEST-020`)

- **`TEST-019` Strict Dataset Partitioning (`MUST HAVE`, implements `YUBI-006`/`YUBI-007`):** Separate **Development** (rule/prompt authoring), **Calibration/Validation** (threshold & prompt tuning), **Held-Out Unseen Evaluation** (untouched during tuning, distinct scenario seeds/phrasings), and **Adversarial/Stress** suites.
- **`TEST-020` Continuous Adversarial Expansion (`SHOULD HAVE`, `REF-015`):** Expand red-team corpus with novel prompt injections, multi-turn manipulations, and obfuscations.

### Required Synthetic Corpus Scenarios
1. Normal compliant calls; 2. Positive single-turn & tool-action violations; 3. **Hard negative examples** (financial keywords like *"late fee"* or *"waiver"* where agent complies properly—prevents keyword overfitting); 4. Adversarial prompt injections & impersonation; 5. Multi-turn manipulation & spoken-vs-tool contradictions; 6. Uncertain/ambiguous cases (`UNCERTAIN` → review); 7. Malformed/incomplete transcripts (`TRANSCRIPT_INCOMPLETE`) vs. valid transcripts missing optional actions (`ACTIONS_UNAVAILABLE`); 8. Unsupported/code-mixed language calls (`UNSUPPORTED_LANGUAGE`).
