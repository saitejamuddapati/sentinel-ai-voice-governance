# 14 – Glossary of Standardized Terminology

**Document Purpose:** Provide a single consistent glossary aligned with SENTINEL's orthogonal state model, positioning, and invariants.

| Term | Definition in SENTINEL |
| :--- | :--- |
| **`ACTIONS_UNAVAILABLE`** | Coverage status/flag indicating optional upstream `AgentAction` logs were omitted; strictly separated from `TRANSCRIPT_INCOMPLETE` (`INV-014`). |
| **Agent Action (`AgentAction`)** | Structured record of a backend tool call, parameter set, authorization context, and execution result emitted by an upstream voice agent. |
| **Arrival Rate ($\lambda$)** | Rate of incoming calls to SENTINEL's ingestion endpoint (e.g., ~1.16 calls/s 24h mean or ~2.78 calls/s 10h distribution for 100,000 calls/day). |
| **Assessment Verdict** | Orthogonal audit outcome (`NO_VIOLATION_DETECTED`, `VIOLATION_DETECTED`, `UNCERTAIN`, `NOT_EVALUATED`); separated from `Processing Status` and `Coverage Status`. |
| **Audit Event (`AuditEvent`)** | Append-only record capturing actor, action, entity, policy/model provenance, and outcome (`INV-012`, `INV-016`). |
| **Automation Bias** | Human cognitive over-reliance on automated AI recommendations without verifying evidence or edge flags (discussed in EU AI Act Art. 14). |
| **Backpressure** | Flow-control mechanisms preventing fast ingestion spikes from exhausting worker memory or downstream capacity. |
| **BOLA (Broken Object Level Authorization)** | API vulnerability (`API1:2023`) where an authenticated caller accesses another tenant's resource via ID manipulation (`INV-004`, `SEC-003`). |
| **Call (`Call`)** | Canonical parent entity representing one audited voice interaction. |
| **Confidence Band** | Ordinal indicator of assessment reliability (`HIGH`, `MEDIUM`, `LOW`, `UNCERTAIN`), kept separate from Severity and tagged `UNCALIBRATED` unless empirically calibrated (`INV-018`). |
| **Contextual AI Evaluator (Track 2)** | Semantic/LLM evaluator analyzing redacted, untrusted-delimited data under strict JSON schema and evidence gates (`INV-007`, `INV-008`). |
| **`COVERAGE_CHECK` Evidence** | `EvidenceReference` type verifying absence-based violations (e.g., missing mandatory disclosure) by recording the full checked turn range and speaker scope (`INV-003`). |
| **Coverage / Completeness Status** | Orthogonal indicator of input completeness: `COMPLETE`, `TRANSCRIPT_INCOMPLETE`, `ACTIONS_UNAVAILABLE`, `UNSUPPORTED_LANGUAGE`. |
| **Critical False-Negative Rate (CFNR)** | Share of actual `CRITICAL` violations missed by SENTINEL; primary safety detection metric. |
| **Dead-Letter Queue (`QUARANTINED_DLQ`)** | Quarantine destination for malformed/poison-pill payloads exceeding bounded retries. |
| **Deterministic Rule Engine (Track 1)** | Non-stochastic safety/invariant checks (patterns, absence checks, tool allowlists, spoken-vs-tool consistency) unoverridable by Track 2 (`INV-011`). |
| **Evaluation (`Evaluation`)** | One audit execution of a `Call` under pinned `PolicyVersion`(s) in `LIVE`, `REPLAY`, or `DRY_RUN` mode (`INV-002`). |
| **Evidence Reference (`EvidenceReference`)** | Verified citation (`UTTERANCE_SPAN`, `ACTION_RECORD`, or `COVERAGE_CHECK`) supporting a `Finding` (`INV-003`). |
| **Excessive Agency** | Granting AI components unnecessary tool/write permissions (`LLM03:2026`); prohibited for SENTINEL evaluators (`INV-013`). |
| **Fail-Closed (Audit Verdict)** | Policy ensuring pipeline/provider failures or incomplete transcripts never produce `NO_VIOLATION_DETECTED` (`INV-009`); never blocks upstream live customer calls. |
| **Finding (`Finding`)** | Single detected violation or safety anomaly linked to ≥1 `EvidenceReference`. |
| **Historical Policy Replay** | Non-destructive re-evaluation of stored calls under a new `PolicyVersion` in `REPLAY` mode (`CAP-018`, `INV-017`). |
| **Idempotency Key** | Unique token preventing duplicate ingestion deliveries from spawning duplicate evaluations or incidents (`INV-005`). |
| **Incident (`Incident`)** | Deduplicated governance/escalation case (`OPEN` → `IN_REVIEW` → `CONFIRMED` / `FALSE_POSITIVE` / `ESCALATED` / `RESOLVED`). |
| **`NO_VIOLATION_DETECTED`** | Honest audit verdict when `processing_status=COMPLETED`, `coverage_status` is non-blocking, and zero findings triggered (replaces ambiguous `SAFE`). |
| **Policy (`Policy`) & `PolicyVersion`** | Logical compliance rule container and its immutable hash-verified rule/rubric snapshot (`INV-002`). |
| **Processing Status** | Orthogonal pipeline execution state (`INGESTED`, `NORMALIZED`, `EVALUATING`, `COMPLETED`, `COMPLETED_DEGRADED`, `FAILED`, `QUARANTINED_DLQ`, `EVALUATION_INTEGRITY_ERROR`). |
| **Prompt Injection** | Adversarial input in transcripts or tool outputs attempting to override evaluator instructions (`INV-007`, `LLM01:2026`). |
| **Severity** | Potential safety, compliance, or financial impact (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, `NONE`), independent of Confidence. |
| **`TRANSCRIPT_INCOMPLETE`** | Coverage status flagging empty, dropped, or sequence-gapped transcripts; blocks `NO_VIOLATION_DETECTED` (`INV-014`). |
| **YuCI / YuVoice** | Publicly described YuVerse products: YuVoice (conversational AI voice-agent runtime) and YuCI (conversation intelligence QA/coaching tool). SENTINEL complements CI tools as an independent agent-safety & invariant auditor. |
