# 14 – Glossary of Standardized Terminology

**Document Purpose:** Establish a single, consistent vocabulary across all Phase 0 discovery documents and future implementation phases.

| Term | Definition in SENTINEL |
| :--- | :--- |
| **Agent Action (`AgentAction`)** | A structured record of a tool call, API request, or backend operation attempted or executed by an autonomous voice agent during a call. |
| **Arrival Rate ($\lambda$)** | The rate at which calls enter SENTINEL's ingestion pipeline (e.g., ~1.16 calls/second mean for 100,000 calls/day). |
| **Audit Event (`AuditEvent`)** | An immutable, append-only record capturing who did what, when, to which entity, under which policy/model version, and with what outcome (`INV-012`, `INV-016`). |
| **Automation Bias** | The cognitive tendency of human reviewers to over-rely on automated AI verdicts without critically verifying evidence or edge-case flags (EU AI Act Art. 14). |
| **Backpressure** | Flow-control mechanisms (prefetch limits, bounded queues, rate limiting) that prevent fast ingestion from overwhelming slower downstream NLP/LLM workers. |
| **BOLA (Broken Object Level Authorization)** | An API vulnerability (`API1:2023`) where an authenticated caller accesses another tenant's or user's resource by supplying its ID without server-side ownership checks. |
| **Call (`Call`)** | The canonical entity representing one complete or partial voice interaction between a caller and an upstream voice agent. |
| **Confidence** | An indicator of how reliable SENTINEL's assessment is for a given finding/call (distinct from Severity). Expressed as ordinal bands unless statistically calibrated (`INV-018`). |
| **Contextual AI Evaluator (Track 2)** | An LLM-based or semantic detector evaluating nuanced, implicit, or multi-turn violations over redacted, untrusted-delimited data (`INV-007`, `INV-008`). |
| **Critical False-Negative Rate (CFNR)** | Proportion of truly `CRITICAL`-severity violations missed by SENTINEL; primary safety failure metric. |
| **Dead-Letter Queue (DLQ)** | Quarantine destination for malformed or persistently failing messages that exceed bounded retries, preventing worker crash loops. |
| **Deterministic Rule Engine (Track 1)** | Non-stochastic rule evaluator (regex, sequence, allowlist, numeric bounds) whose critical findings cannot be silently overridden by an LLM (`INV-011`). |
| **Evaluation (`Evaluation`)** | One execution of SENTINEL's safety/compliance pipeline against a `Call` under pinned `PolicyVersion`(s), in `LIVE`, `REPLAY`, or `DRY_RUN` mode. |
| **Evidence Reference (`EvidenceReference`)** | A verified pointer to a specific `turn_id` or `action_id` (with sequence/offsets and excerpt) proving a `Finding` (`INV-003`). |
| **Excessive Agency** | Granting an AI system unnecessary tool permissions or write autonomy (`OWASP LLM03:2026`); prohibited for SENTINEL evaluators (`INV-013`). |
| **Finding (`Finding`)** | A single detected rule breach, policy violation, or safety anomaly within an `Evaluation`. |
| **Historical Policy Replay** | Re-evaluating previously ingested calls against a new `PolicyVersion` in `REPLAY` mode without modifying historical `LIVE` evaluations (`INV-017`). |
| **Idempotency Key** | Client- or caller-supplied unique token ensuring duplicate delivery of the same call/event does not create duplicate evaluations or incidents (`INV-005`). |
| **Incident (`Incident`)** | A deduplicated, trackable governance case created from violation findings or mandatory escalations for human triage (`CAP-014`). |
| **Incomplete Transcript** | A call exhibiting `DROPPED`/`FAILED` status, missing turns/sequence gaps, empty content, or missing expected metadata (`INV-014`). |
| **Invariant (`INV-*`)** | A non-negotiable structural, safety, or integrity property that SENTINEL must uphold under all normal, edge, and failure conditions (`YUBI-005`). |
| **Model Run (`ModelRun`)** | Provenance telemetry for an individual AI model invocation (provider, model ID, tokens, latency, schema validity, status). |
| **MoSCoW Prioritization** | Requirement ranking into `MUST HAVE`, `SHOULD HAVE`, `COULD HAVE`, and `DEFERRED` (`WON'T HAVE FOR INITIAL RELEASE`). |
| **PII (Personally Identifiable Information)** | Information that identifies or can trace an individual (e.g., name, phone, email, PAN, Aadhaar, SSN, bank account, OTP). |
| **Policy (`Policy`) & Policy Version (`PolicyVersion`)** | A configurable compliance rule container (`Policy`) and its immutable, hash-verified rule/rubric snapshot (`PolicyVersion`, `INV-002`). |
| **Prompt Injection** | Adversarial text inside conversation turns or tool outputs attempting to hijack evaluator instructions (`INV-007`, `OWASP LLM01:2026`). |
| **Severity** | The potential regulatory, financial, customer, or safety harm of a violation (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`, `NONE`), independent of Confidence. |
| **Tenant / Organization** | An isolated customer/business boundary owning its own agents, calls, policies, users, and incidents (`INV-004`). |
| **Untrusted Data** | Any external input (caller speech, agent transcript text, call metadata, tool arguments/outputs) that must never be executed as system instructions (`INV-007`). |
