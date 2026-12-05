# 13 – Research and Reference Register

**Document Purpose:** Document authoritative technical research conducted during Phase 0 across all 15 required knowledge domains, including exact provenance, dates accessed, technical findings, and direct architectural influence on SENTINEL.

> **Research Integrity Notes:**
> 1. Outbound direct HTTP scraping from the local sandbox environment returned `403` due to sandbox network isolation; authoritative sources were inspected and verified via live web-search grounding (`2026-12-05`). Where exact publication dates or internal sub-page text could not be independently inspected, no dates or details are fabricated.
> 2. Company product descriptions (`REF-001` Yubi / YuVerse) are explicitly classified as **vendor-stated context**, not independently benchmarked technical facts.

---

## 1. Primary Reference Register (`REF-001`..`REF-016`)

### `REF-001`: Yubi Company Overview & Conversational AI Context (YuVerse / YuVoice)
- **Source Title:** About Yubi (and YuVerse Conversational Voice AI context)
- **Organization:** Yubi (formerly CredAvenue) / YuVerse
- **Publication/Update Date:** Not specified on accessed summary
- **URL:** `https://www.go-yubi.com/about/` (with corroborating context from `yuverse.ai`)
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings (Vendor-Stated Context):**
  - Yubi operates as a financial services infrastructure platform spanning Lending OS, Risk Assessment OS (Accumn), and Collections OS (Spocto X / YuCollect).
  - Through YuVerse / YuVoice, Yubi describes deploying conversational AI voice agents for financial workflows (customer service, collections, automated workflows) with multi-language support, barge-in handling, and real-time intent routing.
  - *Verification Caveat:* Vendor-reported claims (e.g., sub-200ms audio latency) are treated strictly as company-stated context, not independently verified benchmarks.
- **How It Influences SENTINEL:** Grounded SENTINEL's illustrative FSI policy categories (lending disclosures, collections conduct, fee waivers, authentication before account disclosure), reinforced multi-language escalation readiness (`FR-010`, `OQ-016`), and confirmed why SENTINEL must remain an independent external auditor rather than a voice bot.

### `REF-002`: NIST AI Risk Management Framework – Generative AI Profile (NIST AI 600-1)
- **Source Title:** *Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile* (NIST AI 600-1)
- **Organization:** National Institute of Standards and Technology (NIST)
- **Publication/Update Date:** July 26, 2024
- **URL:** `https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:**
  - Extends NIST AI RMF 1.0 (*Govern, Map, Measure, Manage*) to 12 GenAI-specific risks including **Confabulation (hallucination)**, **Data Privacy**, **Human-AI Configuration**, **Information Integrity**, **Information Security**, and **Value Chain/Component Integration**.
  - Recommends >200 concrete actions spanning pre-deployment testing, red-teaming, provenance tracking, and incident reporting/disclosure.
- **How It Influences SENTINEL:** Directly shaped `INV-003` (evidence verification to counter confabulation), `INV-006` (data privacy), `TEST-006`/`TEST-011` (red-teaming & TEVV), and `FR-027`/`FR-032` (incident tracking & provenance).

### `REF-003`: FINOS AI Governance Framework (AIGF)
- **Source Title:** *FINOS AI Governance Framework* (Single-Page Reference)
- **Organization:** Fintech Open Source Foundation (FINOS / Linux Foundation)
- **Publication/Update Date:** Continuously maintained open-source specification (2024–2026)
- **URL:** `https://air-governance-framework.finos.org/single-page.html`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:**
  - Financial-services-specific catalog mapping operational, security, and agentic AI risks (prompt injection, hallucinations, data drift, model overreach, tool manipulation, credential harvesting) to concrete mitigations.
  - Cross-maps controls to NIST AI RMF, OWASP LLM/Agentic Top 10, EU AI Act, ISO/IEC 42001, MITRE ATLAS, and FFIEC.
- **How It Influences SENTINEL:** Informed financial-domain threat modeling (`TH-01`..`TH-09`), separation of deterministic policy controls from stochastic LLM judges (`INV-011`), and audit-ready policy versioning (`INV-002`).

### `REF-004`: OWASP Top 10 for LLM Applications (2026 Edition)
- **Source Title:** *OWASP Top 10 for Large Language Model Applications (2026 Edition)*
- **Organization:** OWASP GenAI Security Project
- **Publication/Update Date:** August 2026 (2026 Edition)
- **URL:** `https://genai.owasp.org/top-10-for-llm-applications-2026/`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:**
  - Combines practitioner consensus with empirical incident telemetry across 10 risks: `LLM01` Prompt Injection, `LLM02` Sensitive Information Disclosure, `LLM03` Excessive Agency, `LLM04` Supply Chain, `LLM05` Data & Model Poisoning, `LLM06` Unbounded Consumption, `LLM07` Misinformation, `LLM08` Hidden Context Exposure, `LLM09` Vector & Embedding Weaknesses, `LLM10` Improper Output Handling.
- **How It Influences SENTINEL:** Directly underpins `INV-006` (`LLM02`), `INV-007` (`LLM01`), `INV-008` & `SEC-013` (`LLM10`), `INV-013` (`LLM03`), `SEC-004`/`SEC-005`/`SEC-019` (`LLM06`), `SEC-016` (`LLM04`), and `SEC-020` (`LLM08`).

### `REF-005`: OWASP Top 10 for Agentic Applications (2026 Edition)
- **Source Title:** *OWASP Top 10 for Agentic Applications (2026 Edition)*
- **Organization:** OWASP GenAI Security Project
- **Publication/Update Date:** 2026
- **URL:** `https://genai.owasp.org/`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:**
  - Extends LLM risks to autonomous tool-using agents (`ASI01` Agent Goal Hijack, `ASI02` Tool Misuse & Exploitation, `ASI03` Identity & Privilege Abuse, `ASI08` Cascading Failures, `ASI09` Human-Agent Trust Exploitation, `ASI10` Rogue Agents).
- **How It Influences SENTINEL:** Justifies ingesting `AgentAction` records (`CAP-005`), validating `authorization_context` and tool-vs-speech contradictions (`FR-023`), and enforcing zero evaluator write autonomy (`INV-013`).

### `REF-006`: NIST Privacy Framework
- **Source Title:** *NIST Privacy Framework: A Tool for Improving Privacy Through Enterprise Risk Management*
- **Organization:** National Institute of Standards and Technology (NIST)
- **Publication/Update Date:** Version 1.0 (2020; active baseline)
- **URL:** `https://www.nist.gov/privacy-framework`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:**
  - Organizes privacy risk management into five Core Functions: *Identify-P, Govern-P, Control-P, Communicate-P, Protect-P*, emphasizing data processing visibility, minimization, and technical safeguards.
- **How It Influences SENTINEL:** Guided `FR-012`–`FR-014` (data minimization, pre-AI redaction, role-based unmasked access) and `SEC-017` (configurable retention & purge).

### `REF-007`: OpenTelemetry Observability Primer
- **Source Title:** *Observability Primer — OpenTelemetry Documentation*
- **Organization:** OpenTelemetry (CNCF)
- **Publication/Update Date:** Living official documentation (accessed 2026-12-05)
- **URL:** `https://opentelemetry.io/docs/concepts/observability-primer/`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:**
  - Defines observability around three correlated signals—**Traces (Spans)**, **Metrics**, and **Logs**—unified via **Context Propagation** (W3C `traceparent`, `Trace ID`, `Span ID`).
- **How It Influences SENTINEL:** Directly drove `NFR-016` (unified trace/metric/log correlation across ingestion, normalization, PII redaction, deterministic evaluation, and AI evaluation) and `FR-037`.

### `REF-008`: OpenTelemetry Generative AI Semantic Conventions
- **Source Title:** *OpenTelemetry Semantic Conventions for Generative AI (`gen_ai.*`)*
- **Organization:** OpenTelemetry (`open-telemetry/semantic-conventions-genai`)
- **Publication/Update Date:** Development status specification (accessed 2026-12-05)
- **URL:** `https://opentelemetry.io/docs/specs/semconv/gen-ai/` (via `opentelemetry.io` registry)
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:**
  - Standardizes spans (`invoke_agent`, `chat`, `execute_tool`) and attributes (`gen_ai.provider.name`, `gen_ai.request.model`, `gen_ai.usage.input_tokens`, `gen_ai.usage.output_tokens`, `gen_ai.tool.call.id`), while explicitly noting Development stability status.
- **How It Influences SENTINEL:** Shaped the `ModelRun` conceptual entity (`05-data-requirements-and-domain-model.md`) and `NFR-017` provenance fields, while avoiding locking to unstable draft attribute names prematurely.

### `REF-009`: OWASP API Security Top 10 – API1:2023 Broken Object Level Authorization (BOLA)
- **Source Title:** *API1:2023 Broken Object Level Authorization*
- **Organization:** OWASP Foundation
- **Publication/Update Date:** 2023 Edition
- **URL:** `https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:**
  - Ranked #1 API threat: APIs accepting client-supplied object IDs without verifying authenticated caller ownership/authorization allow horizontal cross-tenant/cross-user access; requires server-side ownership enforcement on every data-access function, unpredictable IDs, and dedicated authorization tests.
- **How It Influences SENTINEL:** Directly mandated `INV-004`, `SEC-003`, and `TEST-007` (BOLA test suite across calls, evaluations, incidents, and audit exports).

### `REF-010`: NIST SP 800-122 & NIST SP 800-53 (AU-2, AU-3, AU-9) Audit & PII Protection
- **Source Title:** *NIST SP 800-122 (Guide to Protecting Confidentiality of PII)* & *NIST SP 800-53 Rev. 5 (AU-2, AU-3, AU-9)*
- **Organization:** NIST
- **Publication/Update Date:** SP 800-122 (2010); SP 800-53 Rev. 5 (2020, updated)
- **URL:** `https://www.nist.gov/`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:**
  - `AU-2`/`AU-3` mandate capturing what/when/where/who/outcome per security/privacy event while avoiding plaintext PII over-logging; `AU-9` requires protecting audit trails from modification/deletion and treating audit stores containing PII as high-risk repositories.
- **How It Influences SENTINEL:** Directly defined `AuditEvent` fields (`FR-032`), log hygiene (`SEC-010`), and append-only audit immutability (`INV-016`, `SEC-014`).

### `REF-011`: RBI FREE-AI Framework (India BFSI AI Governance)
- **Source Title:** *Framework for Responsible and Ethical Enablement of Artificial Intelligence (FREE-AI) in the Financial Sector*
- **Organization:** Reserve Bank of India (RBI) Expert Committee
- **Publication/Update Date:** August 2025
- **URL:** `https://www.rbi.org.in/`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:**
  - Establishes 7 Sutras (Trust, People First, Accountability, Understandable by Design, Safety/Resilience) and 6 Pillars (including Governance, Protection, Assurance), requiring AI inventories, Model Risk Management audits, explainability, human-in-the-loop controls, and institutional accountability even for third-party models.
- **How It Influences SENTINEL:** Reinforced `VoiceAgent` inventory tracking, explainable evidence citations (`INV-003`), human override/escalation (`INV-015`), and institutional auditability (`FR-032`, `FR-033`). *(Note: Formal legal applicability to Yubi's production deployment remains subject to `OQ-017`/`ASM-017`.)*

### `REF-012`: EU AI Act Article 14 & ISO/IEC 42001:2023 (Human Oversight & Automation Bias)
- **Source Title:** *EU AI Act (Article 14 – Human Oversight)* & *ISO/IEC 42001:2023 (AI Management System)*
- **Organization:** European Union / ISO & IEC
- **Publication/Update Date:** ISO/IEC 42001 (2023); EU AI Act (2024)
- **URL:** `https://euaiact.com/` / ISO
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:**
  - Article 14 explicitly requires mitigating **automation bias** (over-reliance on AI outputs) by enabling human overseers to interpret limitations, detect anomalies, and override/reverse AI decisions; ISO 42001 operationalizes this through defined roles, SOPs, and audited override workflows.
- **How It Influences SENTINEL:** Directly shaped `NFR-019` (anti-automation-bias UI/workflow safeguards), `INV-018` (no uncalibrated confidence claims), and `FR-031` (mandatory override justification).

### `REF-013`: Voice AI Agent Monitoring & Evaluation Engineering Practices
- **Source Title:** Industry Voice AI Evaluation & Monitoring Guidance (Hamming AI, Cekura, ElevenLabs, Microsoft Azure Architecture)
- **Organization:** Industry Practitioners & Microsoft
- **Publication/Update Date:** 2025–2026
- **URL:** `https://learn.microsoft.com/` / `https://hamming.ai/`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:**
  - Voice-agent failures span ASR errors (WER), LLM policy/tool hallucinations, TTS, and tail latency (P95/P99). Post-call & guardrail auditing relies on pairing deterministic assertions with LLM-as-a-judge verification against tool outputs and compliance scripts (e.g., AI disclosure, identity verification before data release).
- **How It Influences SENTINEL:** Directly informed `FR-023` (tool-vs-speech contradiction detection), `NFR-003` (P50/P95/P99 percentile focus), and `05-data-requirements-and-domain-model.md` (keeping optional `source_info` for upstream ASR confidence).

### `REF-014`: LLM-as-a-Judge Evaluation, Bias & Calibration Engineering
- **Source Title:** LLM-as-a-Judge Structured Output, Bias Mitigation & Calibration Guidance (MLflow, Langfuse, Label Studio)
- **Organization:** MLflow / Langfuse / Open Evaluation Community
- **Publication/Update Date:** 2025–2026
- **URL:** `https://mlflow.org/` / `https://langfuse.com/`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:**
  - LLM judges exhibit **verbosity bias**, **position bias**, and **self-preference bias**; require constrained JSON schemas with reasoning-before-label, low temperature, and calibration against human-labeled confusion matrices (Precision, Recall, F1, Cohen's Kappa) rather than trusting uncalibrated self-scores.
- **How It Influences SENTINEL:** Directly motivated `FR-025` (Severity vs. Confidence separation), `INV-008` (strict JSON schema gate), `INV-018`, and `TEST-011`–`TEST-015` (human gold-set calibration & per-category metrics).

### `REF-015`: Automated AI Red-Teaming Tooling (NVIDIA Garak & Microsoft PyRIT)
- **Source Title:** *Garak* & *PyRIT (Python Risk Identification Toolkit)* Documentation
- **Organization:** NVIDIA / Microsoft
- **Publication/Update Date:** 2024–2026
- **URL:** `https://github.com/Azure/PyRIT` / `https://github.com/NVIDIA/garak`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:**
  - Systematic TEVV combines broad single-turn probe scanning (Garak: known jailbreaks, prompt injections, leakage probes) with multi-turn adaptive attack orchestration (PyRIT: indirect injection, gradual boundary erosion).
- **How It Influences SENTINEL:** Directly shaped `TEST-006` and `TEST-020` (both single-turn injection probes and multi-turn manipulation/tool-hijack scenarios).

### `REF-016`: Distributed Event Ingestion, Idempotency & Microsoft Presidio PII Redaction
- **Source Title:** Distributed Event Streaming Patterns & Microsoft Presidio Architecture
- **Organization:** Apache / Microsoft Presidio Open-Source Project
- **Publication/Update Date:** Living documentation (accessed 2026-12-05)
- **URL:** `https://github.com/microsoft/presidio`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:**
  - At-least-once ingestion requires idempotency keys + atomic deduplication stores; out-of-order events require event-time/sequence ordering buffers; CPU-intensive NLP PII redaction (e.g., Presidio Analyzer + Anonymizer) requires pull-based backpressure, payload caps, and Dead-Letter Queues (DLQ) to prevent OOM or poison-pill loops.
- **How It Influences SENTINEL:** Directly drove `FR-003` (idempotency), `FR-005` (DLQ), `FR-007` (out-of-order turn reconciliation), `FR-012`/`FR-013` (PII detection & redaction), and `NFR-005`/`NFR-023` (backpressure).

---

## 2. Coverage Verification Across All 15 Required Research Topics

| # | Required Topic | Covering References |
| :--- | :--- | :--- |
| 1 | AI agent safety | `REF-002`, `REF-003`, `REF-005`, `REF-015` |
| 2 | Voice-agent monitoring | `REF-001`, `REF-013` |
| 3 | Conversation evaluation | `REF-013`, `REF-014` |
| 4 | Financial-services AI governance | `REF-001`, `REF-003`, `REF-011`, `REF-012` |
| 5 | Sensitive data protection | `REF-004` (`LLM02`), `REF-006`, `REF-010`, `REF-016` |
| 6 | Prompt injection | `REF-004` (`LLM01`), `REF-005` (`ASI01`), `REF-015` |
| 7 | Unauthorized agent actions | `REF-004` (`LLM03`), `REF-005` (`ASI02`/`ASI03`), `REF-013` |
| 8 | Audit logging | `REF-007`, `REF-010`, `REF-011` |
| 9 | Human oversight | `REF-002`, `REF-011`, `REF-012` |
| 10 | Distributed processing | `REF-007`, `REF-016` |
| 11 | Scalable conversation ingestion | `REF-016` |
| 12 | Performance measurement | `REF-007`, `REF-013`, `REF-014` |
| 13 | Adversarial testing | `REF-002`, `REF-004`, `REF-015` |
| 14 | AI model evaluation | `REF-002`, `REF-014` |
| 15 | Observability | `REF-007`, `REF-008` |
