# ADR-009: Contextual Evaluation Strategy

- **1. Decision ID:** `ADR-009`
- **2. Title:** Read-Only Per-Policy Contextual Evaluation (`evaluation-output-schema.json` v1.1) with Prompt Isolation & Schema Gate
- **3. Status:** Accepted (Phase 1; Updated Phase 1.1)
- **4. Context:** Evaluating 20 policies via 20 separate LLM calls per conversation would multiply latency and cost by 20× at 100k calls/day (`ASM-016`, `RISK-009`), while unconstrained LLM outputs risk prompt injection (`INV-007`), hallucinated citations (`INV-003`), and malformed JSON (`INV-008`).
- **5. Problem:** Design Track 2 contextual evaluation to be safe, cost-bounded, verifiable, and strictly read-only.
- **6. Options Considered:** (A) Consolidated semantic rubric evaluation per call (or policy batch) over redacted, XML/delimiter-isolated transcripts emitting strict per-policy `policy_results[]` (`evaluation-output-schema.json` v1.1: `NO_VIOLATION_DETECTED`, `VIOLATION_DETECTED`, `UNCERTAIN`, `NOT_EVALUATED`) per `PolicyVersion.semantic_criteria` (with internal `rubric`) and zero tool permissions; (B) 1-LLM-call-per-policy fan-out; (C) Agentic ReAct evaluator with tool calls.
- **7. Advantages:** Option A reduces LLM calls by ~10×–20× (`NFR-024`), eliminates `LLM03:2026` Excessive Agency (`INV-013`), blocks private chain-of-thought storage, guarantees per-policy outcome fidelity (server rejects duplicate/unknown `policy_code`s, never silently turns omitted/uncertain results into `NO_VIOLATION_DETECTED`, and performs final call aggregation), and validates every cited turn/excerpt against canonical redacted data (`INV-003`).
- **8. Disadvantages:** Very large policy sets (>25 complex semantic rubrics) may require batching into 2–3 rubric groups to maintain LLM attention quality.
- **9. Selected Approach:** **Option A — Read-Only Consolidated Rubric Evaluation + Strict Schema & Evidence Gate.**
- **10. Reasons:** Balances detection quality, bounded token cost (`ASM-015`, `ASM-016`), and strict safety invariants (`INV-003`, `INV-007`, `INV-008`, `INV-013`).
- **11. Security Implications:** Zero write/network/policy tools bound to evaluator (`INV-013`); untrusted text isolated in explicit `<untrusted_conversation_data>` blocks paired with Track 1 non-overridability (`INV-011`); no raw PII transmitted (`INV-006`).
- **12. Performance Implications:** 1 consolidated call (or bounded chunks) keeps median Track 2 service time within `ASM-013` (`P50 ≤ 2.0s`, `P95 ≤ 5.0s`) and caps input/output tokens (`SEC-019`).
- **13. Alternatives Rejected:** Option B (prohibitive cost/latency at 100k/day); Option C (violates `INV-013` zero evaluator autonomy).
- **14. Future Reconsideration Conditions:** Introduce policy-group sharding if tenant active semantic policies exceed ~15–20 rubrics per voice agent.
