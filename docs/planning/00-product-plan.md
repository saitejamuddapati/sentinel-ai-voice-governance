# 00 – SENTINEL Product Plan

- **Project:** SENTINEL (`sentinel-ai-voice-governance`)
- **Full Name:** Intelligent AI Voice Agent Safety, Compliance and Continuous Auditing Platform
- **Challenge:** Yubi Engineering Campus Challenge — Problem Statement 4 (AI Voice Agent Safety & Invariant Verification)
- **Phase:** Phase 1 – Product Planning, System Architecture & Technical Blueprint
- **Authoritative Input:** `docs/discovery/` (`00`–`14`, Phase 0.3 commit `2331216`)

---

## A. Product Vision
To serve as the trusted, vendor-neutral **safety verification and invariant-auditing layer** for autonomous financial voice agents—ensuring every automated customer interaction and backend tool invocation can be continuously verified against versioned policies with deterministic invariants, verifiable evidence, and transparent failure accounting.

## B. Product Mission
Enable engineering, compliance, and risk teams to continuously audit autonomous voice agents operating at 100,000+ daily calls (`YUBI-001`) by catching unauthorized agent actions, spoken-vs-tool contradictions, prompt injections, sensitive data disclosures, and multi-turn safety breaches—complementing upstream voice runtimes (e.g., YuVoice) and conversation intelligence tools (e.g., YuCI) without replacing them or blocking live customer conversations.

## C. Target Users (MVP vs. Post-MVP)
| Role | MVP | Primary Objective | Key Boundaries |
| :--- | :---: | :--- | :--- |
| **Platform Administrator** | Yes | Provision tenants, monitor pipeline health/latency, manage global quotas. | Operational telemetry only; no unapproved tenant transcript browsing. |
| **Organization Administrator** | Yes | Register `VoiceAgent`s, assign policies, issue tenant-scoped integration credentials, manage tenant users. | Strict single-tenant boundary (`INV-004`). |
| **Compliance Administrator** | Yes | Author declarative policies, validate schemas/provenance rules, activate/deprecate immutable `PolicyVersion`s. | Cannot alter historical `LIVE` evaluations or audit logs. |
| **Safety Reviewer** | Yes | Triage prioritized incidents, inspect redacted evidence & coverage/provenance warnings, record review verdicts. | Must provide rationale on overrides (`INV-012`); sees redacted views by default. |
| **Auditor** | Yes | Read-only inspection of immutable `AuditEvent`s, evaluations, policy provenance, and evidence references. | Zero write/mutate permissions (`SEC-002`). |
| **Integration Developer** | Yes | Configure upstream adapters, submit call/action payloads via REST/batch, debug ingestion errors. | Cannot edit policies or resolve compliance incidents. |
| **Management Viewer** | Post-MVP | Review high-level executive risk trends without inspecting individual PII transcripts. | Covered in MVP via aggregated summary metrics. |

## D. User Problems Solved
1. **Unverified Autonomous Tool Agency:** Standard QA/CI tools inspect speech sentiment or scripts but miss unauthorized tool invocations or false verbal confirmations vs. actual backend results (`FR-023`).
2. **Silent AI Evaluator Blind Spots:** LLM-only judges suffer from prompt injection (`INV-007`), schema drift (`INV-008`), hallucinated quotes (`INV-003`), or outage blind spots (`INV-009`, `INV-010`).
3. **False Clearance Under Missing Evidence:** Treating omitted optional tool logs (`ACTIONS_UNAVAILABLE`) as either total failure or blind clearance (`NO_VIOLATION_DETECTED`) corrupts compliance reporting (`FR-044`, `INV-019`).
4. **Hardcoded / Overfitted Rules:** Code-embedded regexes cannot adapt to unseen evaluation policies or adversarial inputs (`YUBI-006`, `YUBI-007`).

## E. Product Objectives
1. **Correctness & Invariant Assurance (35% eval weight):** Enforce `INV-001`..`INV-016`, `INV-018`, `INV-019` with 100% automated invariant pass rate (`TEST-004`).
2. **Engineering Rigor (25% eval weight):** Modular monolith + isolated background worker, pinned dependencies (`YUBI-009`), clean domain boundaries, OpenAPI contracts.
3. **Demonstrable Performance (20% eval weight):** Single-command ≤180s sample E2E execution (`YUBI-008`) plus reproducible bounded 100k/day equivalent throughput verification (`TEST-009a`).
4. **Technical Defence Readiness (20% eval weight):** Explicit separation of processing, verdict, coverage, and incident states; evidence-grounded findings; honest failure/uncertainty escalation.

## F. Product Boundaries
- SENTINEL **is** an independent, post-call safety verification, invariant enforcement, and continuous auditing platform.
- SENTINEL **is NOT** a conversational AI voice bot, ASR/TTS telephony engine, generic call-center sentiment/coaching QA product, or inline call blocker. Fail-closed applies strictly to **audit verdicts** (`INV-009`), never terminating live customer calls.

## G. MVP Scope (Frozen Summary)
Covers the 17 frozen MVP capabilities in [01-frozen-mvp-scope.md](./01-frozen-mvp-scope.md): completed-call transcript ingestion with synchronous Approach A PII/argument redaction before canonical persistence, optional `AgentAction` ingestion with server-derived 5-dimension provenance, Unicode-safe normalization, declarative policy management (canonical DSL fields, rule-level `non_overridable`) + immutable content versioning, Track 1 deterministic rules, Track 2 per-policy contextual AI (`v1.1`) + offline fallback, policy-specific evidence coverage & provenance verification, severity/confidence classification, evidence-backed findings, deduplicated incidents, human review workflow, append-only audit events, OpenTelemetry observability, one-command ≤3-min sample E2E execution, and required unit/invariant/security/bounded-throughput tests.

## H. Post-MVP Scope (Tier B / Tier C)
- **Tier B (`SHOULD`/`COULD HAVE`):** Full Historical Policy Replay job orchestrator (`CAP-018`, `FR-034`, `INV-017`), Policy Dry-Run over curated datasets (`FR-018`), Audit Report Export (`FR-033`, `UJ-009`), interactive BI Analytics UI (`CAP-017`, `FR-036`), cryptographic hash-chain audit checkpoints (`INV-016` Tier B hook), `QUARANTINED_DLQ` advanced ops & 25/s burst stress (`TEST-009b`), automated retention purge (`SEC-017`), outbound non-PII webhooks (`FR-039`).
- **Tier C (Future):** Mid-call incremental streaming, raw audio/ASR ingestion, broad multilingual models beyond English + escalation gate.

## I. Excluded Features (Permanent Non-Goals)
Voice chatbot synthesis, ASR/TTS transport, inline call blocking, generic agent coaching/sentiment scoring, hardcoded rules (`YUBI-006`), evaluator external write autonomy (`INV-013`).

## J. Success Criteria
- All 18 MVP invariants (`INV-001`..`INV-016`, `INV-018`, `INV-019`) pass 100% in automated tests (`TEST-004`).
- One documented command builds and runs sample E2E evaluation in ≤180s (`NFR-001`, `TEST-003`).
- Bounded throughput benchmark (`TEST-009a`) sustains ≥2.78 calls/s (10h business-day equivalent of 100k calls/day) with 100% completion accounting.
- Zero raw detected synthetic PII in logs or outbound AI payloads (`INV-006`, `NFR-010`) and zero cross-tenant leaks (`INV-004`, `NFR-008`).
