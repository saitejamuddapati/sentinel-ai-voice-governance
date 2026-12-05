# 13 – Research and Reference Register

**Document Purpose:** Maintain a rigorously verified register of authoritative external references (`REF-001`..`REF-017`, 22 total entries with split sub-references) covering all 15 required research domains, explicitly separating official regulations/standards, industry governance frameworks, academic research, open-source documentation, and vendor-published product claims.

> **Verification & Citation Policy:**
> - Direct HTTP scraping from the local sandbox returned `403` due to sandbox network isolation; all listed URLs and publication details were verified via live web-search grounding on **`2026-12-05`**.
> - **Vendor-Published Claims (`REF-001`–`REF-001b`):** Statements from Yubi / YuVerse product pages are documented strictly as vendor-published positioning, **not** independently audited facts.
> - **Regulatory Applicability:** Frameworks such as RBI FREE-AI (`REF-011`) and EU AI Act Article 14 (`REF-012`) are documented accurately with their scope boundaries—not misrepresented as universally binding on all voice agents regardless of jurisdiction or risk tier.

---

## 1. Reference Register (`REF-001`..`REF-017`)

### `REF-001`: Yubi Corporate & Financial Platform Overview
- **Source Title:** About Yubi
- **Organization:** Yubi (formerly CredAvenue)
- **Source Type:** **Vendor-Published Material**
- **Publication/Update Date:** Not specified on accessed page
- **URL:** `https://www.go-yubi.com/about/`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Describes Yubi as a financial-services technology platform spanning Lending OS, Risk Assessment OS (Accumn), and Collections OS (Spocto X / YuCollect), providing digital infrastructure across lenders, enterprises, and investors.
- **How It Influences SENTINEL:** Grounded SENTINEL's FSI domain context (lending, underwriting support, collections) and illustrative policy scenarios without assuming proprietary internal APIs.

### `REF-001a`: YuVoice Conversational AI Voice Agent Platform
- **Source Title:** YuVoice – Enterprise Conversational AI Voice Platform
- **Organization:** YuVerse (Yubi AI venture arm)
- **Source Type:** **Vendor-Published Material** (claims not independently benchmarked)
- **Publication/Update Date:** Not specified on accessed page
- **URL:** `https://www.yuverse.ai/yuvoice`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Publicly positions YuVoice as a conversational AI voice-agent platform handling real-world customer workflows, multilingual outreach, dynamic barge-in (VAD), intent routing, and human handoffs (reporting sub-200ms audio latency via persistent WebSockets as a vendor claim).
- **How It Influences SENTINEL:** Clarified the upstream voice-agent runtime under audit: SENTINEL must evaluate transcripts/actions produced by autonomous agents like YuVoice (or third-party bots), support multilingual escalation (`FR-010`), and avoid duplicating ASR/TTS telephony transport.

### `REF-001b`: YuCI Conversation Intelligence & Call Monitoring
- **Source Title:** YuCI Case Study – Automated Call Monitoring & Conversation Intelligence
- **Organization:** YuVerse
- **Source Type:** **Vendor-Published Material** (claims not independently benchmarked)
- **Publication/Update Date:** Not specified on accessed page
- **URL:** `https://www.yuverse.ai/case-studies/yuci/call-monitoring`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Positions YuCI as an AI conversation intelligence tool providing ASR transcription, automated quality scoring, compliance tracking, sentiment/intent analysis, call summaries, and agent coaching (citing vendor-reported scaling from 2% manual sampling to 100% QA monitoring).
- **How It Influences SENTINEL:** Critically shaped SENTINEL's product positioning (`00-product-brief.md`): SENTINEL is **not** a generic sentiment/coaching QA tool competing with YuCI; it is an independent **AI-agent safety verification and invariant-auditing layer** focused on tool authorization, spoken-vs-tool consistency, prompt injection resistance, deterministic invariants, evaluator failure detection, and non-destructive replay.

### `REF-002`: NIST AI Risk Management Framework – Generative AI Profile (NIST AI 600-1)
- **Source Title:** *Artificial Intelligence Risk Management Framework: Generative Artificial Intelligence Profile* (NIST AI 600-1)
- **Organization:** National Institute of Standards and Technology (NIST)
- **Source Type:** **Official Government Framework / Guidance** (voluntary)
- **Publication/Update Date:** July 26, 2024
- **URL:** `https://www.nist.gov/publications/artificial-intelligence-risk-management-framework-generative-artificial-intelligence`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Maps 12 GenAI risk categories—including Confabulation, Data Privacy, Human-AI Configuration, Information Integrity, Information Security, and Value Chain Integration—to >200 actions across *Govern, Map, Measure, Manage*, emphasizing TEVV, red-teaming, provenance, and incident reporting.
- **How It Influences SENTINEL:** Drove `INV-003` (evidence verification against confabulation), `INV-006`, `TEST-006`, `TEST-011`, and `FR-027`/`FR-032`.

### `REF-003`: FINOS AI Governance Framework (AIGF)
- **Source Title:** *FINOS AI Governance Framework* (Single-Page Reference)
- **Organization:** Fintech Open Source Foundation (FINOS / Linux Foundation)
- **Source Type:** **Industry Governance Framework**
- **Publication/Update Date:** Living open-source framework (2024–2026)
- **URL:** `https://air-governance-framework.finos.org/single-page.html`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Financial-services catalog of AI/agentic risks (prompt injection, hallucination, model overreach, tool manipulation, data drift) paired with technical mitigations and cross-mappings to NIST, OWASP, ISO 42001, and EU AI Act.
- **How It Influences SENTINEL:** Informed FSI threat scenarios (`TH-01`–`TH-09`), immutable policy versioning (`INV-002`), and unoverridable deterministic controls (`INV-011`).

### `REF-004`: OWASP Top 10 for LLM Applications (2026 Edition)
- **Source Title:** *OWASP Top 10 for Large Language Model Applications (2026 Edition)*
- **Organization:** OWASP GenAI Security Project
- **Source Type:** **Industry Security Guidance** (community-developed risk awareness guidance, not a formal certifiable standard)
- **Publication/Update Date:** August 4, 2026 (2026 Edition)
- **URL:** `https://genai.owasp.org/top-10-for-llm-applications-2026/`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Categorizes top LLM application risks (`LLM01` Prompt Injection, `LLM02` Sensitive Info Disclosure, `LLM03` Excessive Agency, `LLM04` Supply Chain, `LLM05` Data & Model Poisoning, `LLM06` Unbounded Consumption, `LLM07` Misinformation, `LLM08` Hidden Context Exposure, `LLM09` Vector Weaknesses, `LLM10` Improper Output Handling).
- **How It Influences SENTINEL:** Directly underpins `INV-006`–`INV-008`, `INV-013`, and `SEC-004`, `SEC-005`, `SEC-011`–`SEC-013`, `SEC-016b`, `SEC-019`, `SEC-020`.

### `REF-005`: OWASP Top 10 for Agentic Applications (2026 Edition)
- **Source Title:** *OWASP Top 10 for Agentic Applications (2026 Edition)*
- **Organization:** OWASP GenAI Security Project
- **Source Type:** **Industry Security Guidance** (community-developed risk awareness guidance, not a formal certifiable standard)
- **Publication/Update Date:** December 9, 2025 (2026 Edition)
- **URL:** `https://genai.owasp.org/top-10-for-agentic-applications-2026/`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Defines 10 agent-specific threats (`ASI01` Agent Goal Hijack, `ASI02` Tool Misuse & Exploitation, `ASI03` Identity & Privilege Abuse, `ASI04` Agentic Supply Chain, `ASI05` Unexpected Code Execution, `ASI06` Memory Poisoning, `ASI07` Insecure Inter-Agent Comm, `ASI08` Cascading Failures, `ASI09` Human-Agent Trust Exploitation, `ASI10` Rogue Agents).
- **How It Influences SENTINEL:** Justifies prioritizing `AgentAction` ingestion (`CAP-005`), tool authorization checks (`FR-023`), and zero evaluator write autonomy (`INV-013`).

### `REF-006`: NIST Privacy Framework
- **Source Title:** *NIST Privacy Framework: A Tool for Improving Privacy Through Enterprise Risk Management*
- **Organization:** NIST
- **Source Type:** **Official Government Framework / Guidance** (voluntary)
- **Publication/Update Date:** Version 1.0 (January 16, 2020)
- **URL:** `https://www.nist.gov/privacy-framework`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Structures privacy engineering around *Identify-P, Govern-P, Control-P, Communicate-P, Protect-P*, emphasizing data minimization and technical safeguards.
- **How It Influences SENTINEL:** Guided `FR-012`–`FR-014` (pre-AI redaction, role-restricted unmasked access) and `SEC-017` retention hooks.

### `REF-007`: OpenTelemetry Observability Primer
- **Source Title:** *Observability Primer*
- **Organization:** OpenTelemetry (CNCF)
- **Source Type:** **Open-Source Technical Documentation**
- **Publication/Update Date:** Living documentation (accessed 2026-12-05)
- **URL:** `https://opentelemetry.io/docs/concepts/observability-primer/`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Unifies distributed **Traces (Spans)**, **Metrics**, and **Logs** via W3C `traceparent` context propagation (`Trace ID`, `Span ID`).
- **How It Influences SENTINEL:** Drove `NFR-016` and `FR-037` end-to-end trace correlation across pipeline stages.

### `REF-008`: OpenTelemetry Semantic Conventions for Generative AI
- **Source Title:** *Semantic Conventions for Generative AI Systems (`gen_ai.*`)*
- **Organization:** OpenTelemetry (`open-telemetry/semantic-conventions-genai`)
- **Source Type:** **Open-Source Technical Specification (Development Status)**
- **Publication/Update Date:** Living specification in Development status (accessed 2026-12-05)
- **URL:** `https://opentelemetry.io/docs/specs/semconv/gen-ai/`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Defines spans (`invoke_agent`, `chat`, `execute_tool`) and `gen_ai.*` token/model/provider attributes, noting attributes remain in Development status without stability guarantees.
- **How It Influences SENTINEL:** Shaped the `ModelRun` conceptual attributes (`05-data-requirements`) while keeping telemetry adapters decoupled from unstable draft keys.

### `REF-009`: OWASP API Security Top 10 – API1:2023 Broken Object Level Authorization (BOLA)
- **Source Title:** *API1:2023 Broken Object Level Authorization*
- **Organization:** OWASP Foundation
- **Source Type:** **Industry Security Guidance** (community-developed API security risk guidance, not a formal certifiable standard)
- **Publication/Update Date:** 2023 Edition
- **URL:** `https://owasp.org/API-Security/editions/2023/en/0xa1-broken-object-level-authorization/`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** #1 API vulnerability: endpoints accepting object IDs without verifying authenticated caller/tenant ownership permit cross-tenant access; requires server-side ownership checks on every data lookup and dedicated authorization tests.
- **How It Influences SENTINEL:** Mandated `INV-004`, `SEC-003`, and `TEST-007` BOLA suite.

### `REF-010`: NIST SP 800-122 (PII Confidentiality)
- **Source Title:** *NIST Special Publication 800-122: Guide to Protecting the Confidentiality of Personally Identifiable Information (PII)*
- **Organization:** NIST Computer Security Resource Center (CSRC)
- **Source Type:** **Official Government Technical Guidance**
- **Publication/Update Date:** April 6, 2010
- **URL:** `https://csrc.nist.gov/pubs/sp/800/122/final`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Defines context-based PII confidentiality impact assessment, minimization, and preventing PII accumulation inside operational logs and tracking records.
- **How It Influences SENTINEL:** Drove `FR-013`, `SEC-009`, and `SEC-010` (scrubbing PII before operational log serialization).

### `REF-010a`: NIST SP 800-53 Rev. 5 (Audit & Accountability Controls AU-2, AU-3, AU-9)
- **Source Title:** *NIST Special Publication 800-53 Revision 5: Security and Privacy Controls for Information Systems and Organizations*
- **Organization:** NIST CSRC
- **Source Type:** **Official Government Security Control Catalog**
- **Publication/Update Date:** September 2020 (Update 1: December 10, 2020)
- **URL:** `https://csrc.nist.gov/pubs/sp/800/53/r5/upd1/final`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** `AU-2` (event logging scope), `AU-3` (what/when/where/who/outcome per record), and `AU-9` (protecting audit logs—including PII within logs—from unauthorized read, modification, or deletion via access control and optional cryptographic mechanisms `AU-9(3)`).
- **How It Influences SENTINEL:** Shaped `AuditEvent` fields (`FR-032`), `INV-016` (distinguishing MVP append-only enforcement from future cryptographic hash-chain/WORM protection), and `SEC-014`.

### `REF-011`: RBI FREE-AI Committee Report
- **Source Title:** *Report of the Committee to develop a Framework for Responsible and Ethical Enablement of Artificial Intelligence (FREE-AI) in the Financial Sector*
- **Organization:** Reserve Bank of India (RBI) Expert Committee
- **Source Type:** **Official Regulatory Committee Report / Non-Statutory Guidance**
- **Publication/Update Date:** August 13, 2025
- **URL:** `https://www.rbi.org.in/Scripts/PublicationReportDetails.aspx?ID=1306&UrlPage=`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Establishes 7 Sutras and 26 recommendations across 6 pillars (including Governance, Protection, Assurance), recommending AI inventories, Model Risk Management audits, explainability, and human-in-the-loop accountability. *Applicability Note:* Committee recommendations represent expert guidance for Indian regulated entities rather than automatically binding statutory law unless enacted via formal RBI directions.
- **How It Influences SENTINEL:** Informed `VoiceAgent` inventory tracking, explainable evidence (`INV-003`), and human review governance (`FR-030`, `FR-031`).

### `REF-012`: EU AI Act (Regulation (EU) 2024/1689 – Article 14 Human Oversight)
- **Source Title:** *Regulation (EU) 2024/1689 of the European Parliament and of the Council (Artificial Intelligence Act)*
- **Organization:** European Parliament & Council of the European Union (EUR-Lex)
- **Source Type:** **Official Regulation (Jurisdiction & Risk-Tier Scoped)**
- **Publication/Update Date:** June 13, 2024 (Official Journal: July 12, 2024)
- **URL:** `https://eur-lex.europa.eu/legal-content/EN/TXT/?uri=CELEX:32024R1689`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Article 14 mandates effective human oversight for **high-risk AI systems** (e.g., certain creditworthiness/credit-scoring systems listed in Annex III), specifically warning against **automation bias** (Art. 14(4)(b)) and requiring override/stop capabilities. *Applicability Note:* Applies to AI systems meeting the Act's EU scope and high-risk criteria—**not** automatically to all voice agents globally.
- **How It Influences SENTINEL:** Motivated `NFR-019` (anti-automation-bias warnings, rationale on overrides) and `INV-018` (explicit uncalibrated-score tagging).

### `REF-013`: Hamming AI Voice Agent Evaluation & Latency Guidance
- **Source Title:** *How to Evaluate Voice Agents: Complete Framework for Testing & Monitoring*
- **Organization:** Hamming AI
- **Source Type:** **Vendor-Published Practitioner Guidance** (not independent academic benchmarks or proof of SENTINEL performance)
- **Publication/Update Date:** Published: January 24, 2026 | Last Updated: November 28, 2026
- **URL:** `https://hamming.ai/resources/how-to-evaluate-voice-agents-2026`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Highlights why mean latency masks tail-end failures in live voice pipelines (ASR → LLM → TTS), advocating per-stage P50/P90/P95/P99 percentile tracking and automated evaluation of script/disclosure compliance.
- **How It Influences SENTINEL:** Informed `NFR-003`, `TEST-008`, `TEST-018` percentile measurement and separating arithmetic mean $\bar{W}$ from P50 in Little's Law (`09-scalability`). *Critical Distinction:* Live voice-agent conversational turn latency (measured by Hamming for telephony bots) is completely distinct from SENTINEL's post-call audit processing latency; vendor numbers are never cited as proof of SENTINEL's own performance.

### `REF-014`: Judging LLM-as-a-Judge (Academic Research on Judge Biases)
- **Source Title:** *Judging LLM-as-a-Judge with MT-Bench and Chatbot Arena* (`arXiv:2306.05685`)
- **Organization:** Lianmin Zheng et al. (LMSYS Org / UC Berkeley)
- **Source Type:** **Academic Research Paper (Peer-Reviewed / NeurIPS 2023)**
- **Publication/Update Date:** June 9, 2023 (revised 2023)
- **URL:** `https://arxiv.org/abs/2306.05685`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Empirically documents systematic LLM judge failure modes—**position bias**, **verbosity bias**, and **self-enhancement bias**—showing why raw LLM verdicts require structured rubrics and human-preference validation.
- **How It Influences SENTINEL:** Directly justified `INV-018` (never treating uncalibrated LLM scores as probabilities), `FR-025` (Severity vs. Confidence), and `TEST-011` bias checks.

### `REF-014a`: MLflow GenAI Evaluation & Scorer Calibration Practices
- **Source Title:** *MLflow GenAI Evaluation & Monitoring Documentation*
- **Organization:** MLflow (Linux Foundation)
- **Source Type:** **Open-Source Documentation**
- **Publication/Update Date:** Living documentation (accessed 2026-12-05)
- **URL:** `https://mlflow.org/docs/latest/genai/eval-monitor/`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Recommends pairing deterministic scorers with structured LLM-as-a-judge outputs (reasoning-before-label) calibrated against human-labeled confusion matrices (Precision, Recall, F1).
- **How It Influences SENTINEL:** Shaped `FR-042` (calibration export), `TEST-011`–`TEST-014`, and reasoning-plus-evidence schema validation (`INV-008`).

### `REF-015`: NVIDIA Garak (LLM Vulnerability Scanner)
- **Source Title:** *Garak – LLM Vulnerability Scanner*
- **Organization:** NVIDIA
- **Source Type:** **Open-Source Tool & Documentation**
- **Publication/Update Date:** Active open-source repository (accessed 2026-12-05)
- **URL:** `https://github.com/NVIDIA/garak`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Provides automated single-turn probe scanning for prompt injections, jailbreaks, data leakage, and hallucination vectors.
- **How It Influences SENTINEL:** Guided single-turn adversarial probe categories in `TEST-006`.

### `REF-015a`: Microsoft PyRIT (Multi-Turn AI Red-Teaming Framework)
- **Source Title:** *Python Risk Identification Toolkit (PyRIT)*
- **Organization:** Microsoft AI Red Team
- **Source Type:** **Open-Source Tool & Documentation**
- **Publication/Update Date:** Active open-source repository (accessed 2026-12-05)
- **URL:** `https://github.com/Azure/PyRIT`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Orchestrates multi-turn adaptive adversarial campaigns (indirect prompt injection, gradual boundary erosion, tool-misuse probing).
- **How It Influences SENTINEL:** Guided multi-turn manipulation test scenarios in `TEST-006` and `TEST-020`.

### `REF-016`: Microsoft Presidio (PII Detection & Anonymization)
- **Source Title:** *Microsoft Presidio – Data Protection and De-Identification SDK*
- **Organization:** Microsoft
- **Source Type:** **Open-Source Documentation**
- **Publication/Update Date:** Living documentation (accessed 2026-12-05)
- **URL:** `https://microsoft.github.io/presidio/`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Combines regex/checksum pattern recognizers with NLP entity recognition (`Analyzer` + `Anonymizer`), highlighting CPU/memory costs that require bounded inputs and backpressure in event pipelines.
- **How It Influences SENTINEL:** Informed `FR-012`/`FR-013` layered PII detection, offset-preserving redaction (`05-data-requirements`), and `INV-006` realism boundaries.

### `REF-017`: Apache Kafka 4.1 Producer Idempotence Configuration
- **Source Title:** *Apache Kafka 4.1 Documentation – Producer Configs (`enable.idempotence`)*
- **Organization:** Apache Software Foundation
- **Source Type:** **Open-Source Technical Documentation**
- **Publication/Update Date:** Kafka 4.1 release documentation (accessed 2026-12-05)
- **URL:** `https://kafka.apache.org/41/configuration/producer-configs/`
- **Date Accessed:** `2026-12-05`
- **Relevant Technical Findings:** Documents `enable.idempotence` (default `true` since 3.0, requiring `acks=all`, `retries > 0`, and `max.in.flight.requests.per.connection <= 5`), which prevents duplicate writes caused by **producer-to-broker network retries** within a single producer session.
- **How It Influences SENTINEL:** Clarifies architectural boundaries: broker producer idempotence protects *transport retries* only—it does **not** guarantee end-to-end exactly-once processing across consumers or replace SENTINEL's application-level idempotency keys (`FR-003`), database uniqueness constraints, or incident deduplication (`INV-005`).

---

## 2. Coverage Across All 15 Required Research Domains

| # | Domain | Covering References |
| :--- | :--- | :--- |
| 1 | AI agent safety | `REF-002`, `REF-003`, `REF-005`, `REF-015`, `REF-015a` |
| 2 | Voice-agent monitoring | `REF-001a`, `REF-001b`, `REF-013` |
| 3 | Conversation evaluation | `REF-001b`, `REF-013`, `REF-014`, `REF-014a` |
| 4 | Financial-services AI governance | `REF-001`, `REF-003`, `REF-011`, `REF-012` |
| 5 | Sensitive data protection | `REF-004` (`LLM02`), `REF-006`, `REF-010`, `REF-016` |
| 6 | Prompt injection | `REF-004` (`LLM01`), `REF-005` (`ASI01`), `REF-015`, `REF-015a` |
| 7 | Unauthorized agent actions | `REF-004` (`LLM03`), `REF-005` (`ASI02`/`ASI03`) |
| 8 | Audit logging | `REF-007`, `REF-010a`, `REF-011` |
| 9 | Human oversight | `REF-002`, `REF-011`, `REF-012` |
| 10 | Distributed processing | `REF-007`, `REF-017` |
| 11 | Scalable conversation ingestion | `REF-016`, `REF-017` |
| 12 | Performance measurement | `REF-007`, `REF-013`, `REF-014a` |
| 13 | Adversarial testing | `REF-002`, `REF-004`, `REF-015`, `REF-015a` |
| 14 | AI model evaluation | `REF-002`, `REF-014`, `REF-014a` |
| 15 | Observability | `REF-007`, `REF-008` |
