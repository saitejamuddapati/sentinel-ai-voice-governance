# 00 – Product Brief: SENTINEL

- **Project:** SENTINEL (`sentinel-ai-voice-governance`)
- **Full Name:** Intelligent AI Voice Agent Safety, Compliance and Continuous Auditing Platform
- **Challenge:** Yubi Engineering Campus Challenge — Problem Statement 4 (AI Voice Agent Safety & Invariant Verification)
- **Phase:** Phase 0 – Requirements Discovery and Product Definition
- **Status:** Baseline Draft (Pre-Architecture / Pre-Implementation)

---

## 1. Executive Problem Statement

Autonomous AI voice agents operating in financial services execute high-stakes customer interactions—ranging from collections and loan servicing to customer support and payment guidance—at enterprise scale. Yubi's Problem Statement 4 (`YUBI-001`) establishes the core mandate:

> *"Establish a rigorous validation framework to continuously audit autonomous voice agents operating at a scale of 100,000 daily calls against policy violations and safety breaches."*

As financial institutions adopt conversational voice agents, failures cannot be evaluated solely via manual spot-checks or ad-hoc prompt reviews. At 100,000 calls/day, unmonitored conversational drift, prompt injection, hallucinated financial terms, unauthorized tool invocations, or unredacted sensitive data exposure create immediate regulatory, financial, and reputational risk.

**SENTINEL** addresses this by acting as an **independent governance, validation, monitoring, and continuous auditing platform** for autonomous voice agents.

---

## 2. Core Product Identity & Non-Goals

| Dimension | SENTINEL Definition |
| :--- | :--- |
| **What SENTINEL IS** | An independent, external safety, policy-compliance, and invariant-verification auditing platform that ingests voice-agent conversations and tool-action records, evaluates them against versioned policies, extracts verifiable evidence, enforces safety invariants, and supports human review and auditability. |
| **What SENTINEL IS NOT** | SENTINEL is **NOT** an AI voice chatbot, **NOT** an ASR/TTS media server, **NOT** a replacement for the upstream voice agent (e.g., YuVoice or any other voice runtime), and **NOT** an autonomous execution agent capable of mutating external customer accounts or financial ledgers. |

---

## 3. Provenance Taxonomy (Strict Requirement Hygiene)

To prevent fabricated specifications during Phase 0, every requirement, constraint, and assumption across this discovery baseline is explicitly tagged with its origin:

1. **`Yubi-Explicit`**: Directly mandated by Yubi's Problem Statement 4 or official assignment rules.
2. **`Derived-Guidance`**: Derived from authoritative engineering, security, privacy, observability, or financial AI governance frameworks (see [13-research-and-reference-register.md](./13-research-and-reference-register.md)).
3. **`Proposed-Enhancement`**: Product capabilities proposed by the SENTINEL architecture team to make the platform production-grade and defensible.
4. **`Assumption`**: Working engineering assumptions required to unblock design where upstream Yubi specifications are silent (tracked in [10-assumptions-and-open-questions.md](./10-assumptions-and-open-questions.md)).
5. **`Open-Question`**: Unresolved items requiring Yubi clarification before production integration.

---

## 4. Authoritative Assignment Constraints

The following constraints are binding across all phases (`YUBI-001` through `YUBI-012`):

- **Workload Target (`YUBI-001`):** Continuous auditing designed for autonomous voice agents operating at 100,000 daily calls.
- **Stack Flexibility (`YUBI-002`):** Any suitable technology stack may be used (intentionally **not** locked in Phase 0).
- **AI Assistance Governance (`YUBI-003`):** AI development assistants are permitted, subject to a mandatory AI assistance audit log.
- **Engineering Rigor (`YUBI-004`–`YUBI-009`):** Professional repository structure; automated tests demonstrating important invariants; strict prohibition of hardcoded or over-fitted solutions; resilience to unseen and adversarial inputs; pinned dependencies; and **one documented command** that builds and runs the solution end-to-end on sample evaluation data within **3 minutes**.
- **Submission & Evaluation (`YUBI-010`–`YUBI-012`):** Exact Git commit SHA; `SUBMISSION.md` ≤ 800 words; evaluated on **Correctness (35%)**, **Software Engineering (25%)**, **Performance (20%)**, and **Technical Defence (20%)**.

> **Source Document Inconsistency Note (`DOC-INC-001`, `DOC-INC-002`):** Page 2 of the source challenge document contains mismatched illustrative examples (referencing a Low-Latency Smart Order Router for Problem 4, and citing Problem 7 / Problem 10 despite only 5 problems existing). Per authoritative instructions, those Page 2 anomalies are explicitly excluded and documented in [10-assumptions-and-open-questions.md](./10-assumptions-and-open-questions.md).

---

## 5. High-Level Conceptual Architecture (Phase 0 View)

```mermaid
flowchart LR
    VA["Upstream Voice Agent Platforms<br/>(Transcripts + Metadata + Tool Logs)"] -->|"REST / Batch Ingestion<br/>(Idempotent, Tenant-Scoped)"| ING["Ingestion & Normalization Layer"]
    ING -->|"Schema Validation,<br/>Turn Ordering, Completeness Check"| PII["Sensitive Data Protection<br/>(PII Detection & Redaction)"]
    PII -->|"Sanitized Canonical<br/>Conversation Record"| DET["Hybrid Safety Evaluation Engine"]
    POL["Versioned Policy Registry"] --> DET
    DET -->|"Track 1: Deterministic Rules<br/>& Invariant Checks"| AGG["Risk Scoring, Evidence Binding<br/>& Classification"]
    DET -->|"Track 2: Contextual AI Evaluator<br/>(Untrusted Data Isolation + Schema Gate)"| AGG
    AGG -->|"Confirmed / Suspected Violations<br/>or Escalations"| INC["Incident & Human Review Queue"]
    AGG -->|"Immutable Event Record"| AUD["Append-Only Audit Trail"]
    INC -->|"Reviewer Decisions"| AUD
    POL -->|"Updated Policy Version"| REP["Historical Policy Replay"]
    AUD --> REP
    DET --> OBS["Observability & Analytics<br/>(Traces, Metrics, Structured Logs)"]
```

*(Note: Conceptual diagram only; technology components and runtime boundaries will be designed in Phase 1.)*

---

## 6. Key Design Principles Governing SENTINEL

1. **Defense-in-Depth (Deterministic + Contextual):** Critical rules (e.g., prohibited promises, missing disclosures, unauthorized tool calls, PII leakage) must be checked deterministically and must never be silently overridden by an LLM evaluator (`INV-011`).
2. **Untrusted Input Isolation:** Conversation transcripts and tool arguments are strictly **untrusted data** (`INV-007`). Evaluators must never treat transcript text as system instructions or grant LLMs authority to trigger external side effects (`INV-013`).
3. **Fail-Closed / Honest Status Accounting:** Evaluation failures, timeouts, or schema errors must never be recorded as `SAFE` (`INV-009`, `INV-010`). Incomplete transcripts must be flagged explicitly (`INV-014`).
4. **Evidence-Grounded Explainability:** Every finding must cite exact turn/action evidence references and the exact policy version applied (`INV-002`, `INV-003`).
5. **Severity vs. Confidence Separation:** *Severity* measures potential business/safety/regulatory harm; *Confidence* measures evaluator reliability. Uncalibrated LLM self-reported confidence scores are never treated as statistically calibrated probabilities.
6. **Tenant & Object Isolation:** Multi-tenant isolation and object-level authorization prevent cross-tenant exposure (`INV-004`, OWASP `API1:2023`).
7. **Post-Call Primary MVP, Streaming-Ready Schema:** Because raw audio and real-time voice interception APIs are unconfirmed (`OQ-001`, `OQ-002`, `OQ-003`), the initial MVP focuses on post-call transcripts and tool-action logs while maintaining an event-ready canonical model for future incremental/streaming ingestion.

---

## 7. Phase 0 Document Map

- [01-scope-and-boundaries.md](./01-scope-and-boundaries.md) — MoSCoW analysis of all 20 proposed capabilities, MVP vs. future vs. excluded scope.
- [02-stakeholders-and-user-journeys.md](./02-stakeholders-and-user-journeys.md) — Role evaluation (MVP vs. post-MVP) and 9 end-to-end user journeys.
- [03-functional-requirements.md](./03-functional-requirements.md) — `FR-001`..`FR-042` across 12 functional domains.
- [04-non-functional-requirements.md](./04-non-functional-requirements.md) — `NFR-001`..`NFR-024` across 12 quality attributes.
- [05-data-requirements-and-domain-model.md](./05-data-requirements-and-domain-model.md) — Input payload contracts (mandatory/optional/unknown) and 17 conceptual entities.
- [06-safety-invariants-and-policy-requirements.md](./06-safety-invariants-and-policy-requirements.md) — `INV-001`..`INV-018` enforcement, testing, and failure behavior + policy lifecycle.
- [07-security-privacy-and-threat-model.md](./07-security-privacy-and-threat-model.md) — `SEC-001`..`SEC-020`, STRIDE/OWASP threat model, adversarial scenarios.
- [08-testing-and-evaluation-strategy.md](./08-testing-and-evaluation-strategy.md) — `TEST-001`..`TEST-020`, 11 test layers, metrics, anti-leakage dataset design.
- [09-scalability-and-performance-requirements.md](./09-scalability-and-performance-requirements.md) — 100k/day arrival rate math, peak unknowns, 5 separated benchmark targets.
- [10-assumptions-and-open-questions.md](./10-assumptions-and-open-questions.md) — `ASM-001`..`ASM-018`, `OQ-001`..`OQ-018`, source document inconsistencies.
- [11-risk-register.md](./11-risk-register.md) — `RISK-001`..`RISK-018` with severity, likelihood, and mitigations.
- [12-yubi-requirement-traceability.md](./12-yubi-requirement-traceability.md) — Master traceability matrix linking every ID (`YUBI-*`, `FR-*`, `NFR-*`, `SEC-*`, `INV-*`, `TEST-*`).
- [13-research-and-reference-register.md](./13-research-and-reference-register.md) — Structured findings from 16 authoritative references across 15 domains.
- [14-glossary.md](./14-glossary.md) — Standardized terminology across all Phase 0 artifacts.
