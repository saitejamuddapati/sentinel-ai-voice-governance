# 00 – Product Brief: SENTINEL

- **Project:** SENTINEL (`sentinel-ai-voice-governance`)
- **Full Name:** Intelligent AI Voice Agent Safety, Compliance and Continuous Auditing Platform
- **Challenge:** Yubi Engineering Campus Challenge — Problem Statement 4 (AI Voice Agent Safety & Invariant Verification)
- **Phase:** Phase 0.3 – Final Requirements Validation and Closure
- **Status:** Final Validated Phase 0 Baseline (Pre-Architecture / Pre-Implementation)

---

## 1. Executive Problem Statement

Autonomous AI voice agents operating in financial services execute high-stakes customer interactions—ranging from collections and loan servicing to onboarding and customer support—at enterprise scale. Yubi's Problem Statement 4 (`YUBI-001`) states:

> *"Establish a rigorous validation framework to continuously audit autonomous voice agents operating at a scale of 100,000 daily calls against policy violations and safety breaches."*

At 100,000 calls/day, unmonitored conversational drift, prompt injection, hallucinated financial statements, unauthorized backend tool invocations, or unredacted sensitive data exposure create severe operational, financial, and compliance risk. **SENTINEL** addresses this challenge as an **independent AI-agent safety verification and invariant-auditing layer**.

---

## 2. Product Positioning & Ecosystem Complementarity (Yubi / YuVerse Context)

Publicly available Yubi / YuVerse product documentation describes two distinct conversational AI offerings (treated strictly as **vendor-published claims**, not independently verified facts; see `REF-001`, `REF-001a`, `REF-001b` in [13-research-and-reference-register.md](./13-research-and-reference-register.md)):

| Product / Layer | Publicly Stated Role | Relationship to SENTINEL |
| :--- | :--- | :--- |
| **YuVoice** (`yuverse.ai/yuvoice`) | Conversational AI voice-agent runtime handling customer phone interactions, workflows, barge-in, and routing. | **Upstream System Under Audit:** SENTINEL evaluates conversations and tool-action logs emitted by YuVoice (or any other voice-agent platform). |
| **YuCI** (`yuverse.ai/case-studies/yuci/call-monitoring`) | Conversation Intelligence platform focused on ASR transcription, call QA scoring, compliance monitoring, sentiment analysis, summaries, and agent coaching. | **Complementary Layer:** Generic CI tools optimize customer experience, call quality, and agent coaching. SENTINEL does **not** compete as another sentiment/coaching tool; it provides **agentic safety verification and invariant auditing**. |
| **SENTINEL** | **Independent AI-Agent Safety Verification & Invariant-Auditing Platform.** | Sits independently beside voice agents and CI pipelines to verify safety invariants, tool authorization, spoken-vs-tool consistency, prompt-injection resistance, and policy/model provenance. |

### SENTINEL's Differentiated Priorities
1. **Unauthorized agent action detection** & **tool-call authorization verification** (`AgentAction` validation).
2. **Spoken-response vs. tool-result consistency** (catching agents claiming actions succeeded when backend tools failed or were unauthorized).
3. **Multi-turn manipulation detection** & **prompt injection resistance** (`INV-007`).
4. **Deterministic safety invariants** that cannot be silenced by LLM evaluators (`INV-011`).
5. **Evidence-grounded findings** supporting both utterance spans and absence-based compliance checks (`INV-003`).
6. **Policy and model version provenance** (`INV-002`, `NFR-017`) and **explicit evaluator failure detection** (`INV-009`, `INV-010`).
7. **Non-destructive historical verification** (preserving original live audit verdicts during policy replay, `INV-017`).

| Dimension | SENTINEL Definition |
| :--- | :--- |
| **What SENTINEL IS** | An independent AI-agent safety verification and invariant-auditing platform that ingests voice-agent transcripts, metadata, and tool-action records, enforces deterministic + contextual safety checks, binds findings to verifiable evidence, tracks failures honestly, and supports human oversight. |
| **What SENTINEL IS NOT** | SENTINEL is **NOT** an AI voice chatbot, **NOT** an ASR/TTS media proxy, **NOT** a generic call-center sentiment/coaching dashboard, **NOT** a replacement for YuVoice or YuCI, and **NOT** an autonomous execution agent authorized to mutate customer accounts or block live calls inline. |

---

## 3. Provenance Taxonomy (Strict Requirement Hygiene)

Every requirement, constraint, and assumption is explicitly tagged with its origin:

1. **`Yubi-Explicit`**: Directly mandated by Yubi's Problem Statement 4 or official assignment rules (`YUBI-001`–`YUBI-012`).
2. **`Derived-Guidance`**: Derived from authoritative security, privacy, observability, or AI governance frameworks (`REF-002`–`REF-017` in [13-research-and-reference-register.md](./13-research-and-reference-register.md)).
3. **`Proposed-Enhancement`**: Product capabilities or architectural mechanisms proposed by the SENTINEL team.
4. **`Assumption`**: Provisional working engineering baselines requiring validation (`ASM-001`–`ASM-020`).
5. **`Open-Question`**: Unresolved items requiring Yubi clarification (`OQ-001`–`OQ-019`).

---

## 4. Authoritative Assignment Constraints

- **Workload Target (`YUBI-001`):** Continuous auditing designed for autonomous voice agents operating at 100,000 daily calls.
- **Stack Flexibility (`YUBI-002`):** Any suitable technology stack may be used (intentionally **not** locked in Phase 0/0.1).
- **AI Assistance Audit (`YUBI-003`):** AI assistants permitted; `SUBMISSION.md` must include an **AI Assistance Audit Log** listing tools used and documenting at least one genuine AI-generated error, its diagnosis, and correction.
- **Repository & Build (`YUBI-004`–`YUBI-009`):** Professional structure (`README.md`, `SUBMISSION.md`, `Dockerfile`/pinned build config, `src/`, `tests/`); automated invariant tests; no hardcoded/over-fitted logic; resilience to unseen/adversarial inputs; pinned dependencies; **one documented command** building and running end-to-end on sample data within **3 minutes**.
- **Submission & Evaluation (`YUBI-010`–`YUBI-012`):** Exact Git commit SHA; `SUBMISSION.md` ≤ 800 words; scored on **Correctness (35%)**, **Software Engineering (25%)**, **Performance (20%)**, and **Technical Defence (20%)**.

> **Source Document Inconsistency Note (`DOC-INC-001`, `DOC-INC-002`):** Assignment Page 2 contains a mismatched Problem 4 example ("Low-Latency Smart Order Router") and references non-existent Problems 7 and 10. Both are excluded (see [10-assumptions-and-open-questions.md](./10-assumptions-and-open-questions.md)).

---

## 5. High-Level Conceptual Architecture & Orthogonal State Model

```mermaid
flowchart LR
    VA["Upstream Voice Agent / CI Pipeline<br/>(Transcripts + Metadata + Agent Actions)"] -->|"REST / Batch Ingestion<br/>(Idempotent, Tenant-Scoped)"| ING["Ingestion & Normalization Layer"]
    ING -->|"Turn Ordering +<br/>Coverage / Completeness Check"| PII["Sensitive Data Protection<br/>(PII Detection & Redaction)"]
    PII -->|"Redacted Canonical<br/>Record + Integrity Hashes"| STORE["Canonical Retained Store<br/>(Call, Turns, Available Actions)"]
    STORE --> DET["Hybrid Safety Verification Engine"]
    POL["Versioned Policy Registry<br/>(Immutable Policy Content)"] --> DET
    DET -->|"Track 1: Deterministic Invariants<br/>& Tool Authorization Checks"| AGG["Policy Coverage, Verdict,<br/>Evidence & Risk Classifier"]
    DET -->|"Track 2: Contextual AI Evaluator<br/>(Untrusted Data Isolation + Schema Gate)"| AGG
    AGG -->|"Violations / Escalations /<br/>Evaluator Failures"| INC["Incident & Human Review Queue"]
    AGG -->|"Immutable Outcome Record"| AUD["Append-Only Audit Trail"]
    INC -->|"Reviewer Decisions"| AUD
    STORE -->|"Retained Canonical Records<br/>(LIVE Evaluations Untouched)"| REP["Non-Destructive Historical Replay<br/>(Tier B / Should-Have)"]
    POL -->|"Selected Immutable PolicyVersion"| REP
    REP -->|"Replay Verdict & Outcome"| AUD
    DET --> OBS["OpenTelemetry Observability<br/>(Traces, Metrics, Scrubbed Logs)"]
```

### Orthogonal State Model (Enforced Across All Documents)
SENTINEL separates four independent state dimensions so that pipeline failures or missing data are never conflated with safe behavior:
1. **Processing Status:** `INGESTED` → `NORMALIZED` → `EVALUATING` → `COMPLETED` | `COMPLETED_DEGRADED` | `FAILED` | `QUARANTINED_DLQ` | `EVALUATION_INTEGRITY_ERROR`.
2. **Assessment Verdict:** `NO_VIOLATION_DETECTED` | `VIOLATION_DETECTED` | `UNCERTAIN` | `NOT_EVALUATED` *(never `SAFE` — avoids implying an absolute mathematical guarantee; fail-closed applies to audit outcomes and never blocks upstream live customer calls)*.
3. **Coverage / Completeness Status:** `COMPLETE` | `TRANSCRIPT_INCOMPLETE` | `ACTIONS_UNAVAILABLE` | `UNSUPPORTED_LANGUAGE`.
4. **Incident / Human Review Status:** `OPEN` → `IN_REVIEW` → `CONFIRMED` | `FALSE_POSITIVE` | `ESCALATED` | `RESOLVED`.
