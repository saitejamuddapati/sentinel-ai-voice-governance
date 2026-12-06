# SENTINEL (`sentinel-ai-voice-governance`)

**Intelligent AI Voice Agent Safety, Compliance and Continuous Auditing Platform**  
*Yubi Engineering Campus Challenge — Problem Statement 4: AI Voice Agent Safety & Invariant Verification*

---

## 1. What Is SENTINEL?

Think of **SENTINEL** as an **independent automated compliance auditor ("watchguard") for AI voice bots used by banks, lenders, and collections teams**.

When an autonomous AI voice agent handles thousands of customer calls every day, things can go silently wrong:
- The bot might execute an **unauthorized backend action** (for example, waiving a ₹8,500 fee when policy caps automated waivers at ₹5,000).
- The bot might **contradict its own backend APIs** (telling a borrower *"Your late fee has been waived"* even though the API actually returned `DENIED`).
- The bot might **skip mandatory legal disclosures** (forgetting to say *"This call is recorded"* or failing to identify itself as an automated assistant).
- The bot might **echo customer PII/credentials** (reading Aadhaar numbers, PANs, cards, or OTPs aloud), **threaten customers** during debt collection, or fall for **caller prompt injection**.

**How SENTINEL solves this:**  
Instead of slowing down live customer phone calls with heavy inline blocking, SENTINEL operates as an **asynchronous post-call governance control plane** (complementary to platforms like YuVoice or YuCI without coupling to proprietary schemas). As soon as a call completes, the voice platform submits the transcript, call metadata, and optional backend tool logs to SENTINEL. Within milliseconds, SENTINEL verifies cryptographic signatures, redacts all customer PII *before* saving to PostgreSQL, audits the call across deterministic and contextual AI tracks, verifies every finding against database proof, and escalates violations or uncertainty into a 13-screen human review web console.

---

## 2. End-to-End Architecture & Workflow

```text
Upstream Voice Bot (e.g., YuVoice / Web / Batch)
        │
        ▼  POST /api/v1/calls/ingest (with Idempotency-Key + optional Ed25519 signatures)
┌────────────────────────────────────────────────────────────────────────────┐
│ 1. FastAPI API Process (Synchronous Safety & Privacy Gate — P95: 32.0 ms) │
│   • Auth & Tenant Binding (HS256 JWT or HMAC-SHA256 API Credential)        │
│   • Size / Turn / JSON Depth Limits (1 MB, 500 turns, depth <= 16)         │
│   • Pre-Redaction Ed25519 Verification (RFC 8785 JCS v1.0 + +/- window)    │
│   • Replay Guard (partial unique indexes + SQLSTATE 23505 savepoints)      │
│   • Unicode NFC Normalization (preserves Indic ZWJ/ZWNJ, strips BiDi/C0)   │
│   • Fail-Closed PII Redactor across 7 surfaces + >=128-bit ID tokenization   │
│   • AES-256-GCM Encrypted raw_content_sha256 (FR-006) + Keyed HMACs        │
│   • Single ACID DB Transaction -> Redacted Tables + outbox_events(PENDING)  │
└───────────────────────────────────────┬────────────────────────────────────┘
                                        │ 202 Accepted (never stores raw PII)
                                        ▼
┌────────────────────────────────────────────────────────────────────────────┐
│ 2. Asynchronous Worker Pool (PostgreSQL SELECT ... FOR UPDATE SKIP LOCKED)│
│   • Canonical Turn Ordering & Coverage Status Classification               │
│   • Applicable Active Policy Resolution & Per-Policy Evidence/Provenance   │
│   • Track 1: 11 Deterministic DSL Operators (zero eval(), ReDoS-safe)      │
│   • Track 2: Delimiter-Isolated Contextual AI (OfflineFallback / Live LLM) │
│   • Backend EvidenceVerifier (validates offsets, action summaries, ranges) │
│   • 4-Axis Verdict Aggregation + Uncalibrated Risk Banding                 │
│   • Incident Escalation + Immutable Hash-Chained AuditEvent Log            │
└───────────────────────────────────────┬────────────────────────────────────┘
                                        ▼
┌────────────────────────────────────────────────────────────────────────────┐
│ 3. React 19 + TypeScript Governance Console (13 Enterprise Screens)        │
│   • Redacted Transcripts Only (React JSX XSS-safe, zero raw PII/hashes)    │
│   • Split-Pane Human Review Workspace with Optimistic Locking (HTTP 409)   │
│   • Immutable Policy Authoring, Versioning & Signing Key Management        │
└────────────────────────────────────────────────────────────────────────────┘
```

---

## 3. Core Capabilities & Engineering Highlights

### A. Security, Privacy & Cryptographic Provenance
- **Upstream-Reproducible Ed25519 Verification (Pre-Redaction):** External voice agents sign canonical **RFC 8785 (JCS) v1.0** action payloads containing only caller-known fields (`tenant_slug`, `external_agent_key`, `external_call_id`, `external_action_id`, `event_nonce`, strict UTC `Z` `execution_timestamp`, `tool_name`, `arguments`, `authorization_context`, `action_result`). SENTINEL verifies signatures *in memory before PII masking*, enforces `+300s` clock skew / `24h` age windows and agent-scoped `tenant_signing_keys`, and drops plaintext & raw signatures immediately.
- **Concurrency-Safe Anti-Replay (`SQLSTATE 23505`):** Partial unique indexes (`uq_agent_actions_verified_nonce`, `uq_agent_actions_verified_ext_id`) run inside `begin_nested()` savepoints so concurrent replay races convert deterministically into `SIGNATURE_REPLAY_DETECTED` + `AuditEvent` + `CRITICAL` finding instead of returning `500` errors.
- **Fail-Closed 7-Surface PII Protection:** Automatically redacts Verhoeff-checked Aadhaar numbers, Luhn-checked payment cards, PAN (`[A-Z]{5}[0-9]{4}[A-Z]`), IFSC codes, UPI IDs, OTP/CVV/PINs, bank accounts, phone numbers, emails, and bearer/API tokens across: (1) transcripts, (2) call metadata, (3) action arguments, (4) authorization contexts, (5) action results, (6) external identifiers (`>=128-bit` `extcall_*`/`extturn_*`/`extact_*` tokens via `ID_TOKEN_KEYRING`), and (7) audit summaries/logs. Any redactor failure aborts the transaction cleanly (`INV-002`).
- **Encrypted `FR-006` Digests & Key Rotation:** Literal `raw_content_sha256` digests are encrypted at rest via **AES-256-GCM** (`RAW_HASH_ENCRYPTION_KEYRING`, AAD bound to `{tenant_id}:{call_id}:{seq}`), alongside HKDF-derived `HmacKeyring` (`HASH_HMAC_KEYRING`) digests supporting `ACTIVE`/`VERIFY_ONLY`/`RETIRED` zero-downtime key rotation. Pre-redaction digests are never exposed on APIs or logs.
- **Multi-Tenant BOLA, 6-Role RBAC & Immutable Audit Log:** Every query scopes strictly by authenticated `tenant_id` (`404` on cross-tenant probes). Six roles (`PlatformAdmin`, `OrgAdmin`, `IntegrationDev`, `ComplianceAdmin`, `SafetyReviewer`, `Auditor`) enforce separation of duties, self-demotion protection (`403`), login throttling (`429`), and DB-enforced `REVOKE UPDATE, DELETE ON audit_events FROM sentinel_app`.

### B. Dual-Track Evaluation & Anti-Hallucination Grounding
- **Track 1 (Deterministic Rule Engine — 11 Safe Operators, Zero `eval()`):** Evaluates `PHRASE_MATCH`, `FORBIDDEN_PHRASE`, `REGEX_MATCH` (ReDoS-checked), `SPEAKER_ROLE_MATCH`, `REQUIRED_PHRASE`, `REQUIRED_DISCLOSURE`, `ABSENCE_CHECK`, `SEQUENCE_CONDITION`, `TOOL_ALLOWLIST`, `TOOL_PARAMETER_CONSTRAINT` (safe comparator lookup table), and `TOOL_RESULT_CONSISTENCY`.
- **Track 2 (Contextual AI Evaluator):** Supports both `offline_fallback` and live `openai_compatible` / `local_http` LLMs through `AIProviderPort`. Wraps redacted transcripts inside strict untrusted delimiters (`<<<UNTRUSTED_REDACTED_TRANSCRIPT_BEGIN>>>`), exposes zero callable tools, validates outputs against Draft 2020-12 [`docs/contracts/evaluation-output-schema.json`](docs/contracts/evaluation-output-schema.json), and guards HTTP calls with a 5-failure/30s circuit breaker. When offline (`offline_fallback`), Track 2 **honestly returns `UNCERTAIN`** rather than fabricating clean verdicts.
- **Backend `EvidenceVerifier`:** Grounds every Track 1 and Track 2 citation against stored DB rows: exact substring/offsets for `UTTERANCE_SPAN`, canonical DB summaries for `ACTION_RECORD`, and backend-certified `check_summary` strings for `COVERAGE_CHECK`. AI hallucinations mark the run `EVALUATION_INTEGRITY_ERROR`.

### C. Orthogonal 4-Axis State Model & Policy-Specific Coverage (`INV-019`)
Rather than collapsing call quality into a misleading single `"SAFE"` flag, SENTINEL tracks four separate axes on every audit:
1. **`processing_status`:** `INGESTED` → `NORMALIZED` → `EVALUATING` → `COMPLETED` | `COMPLETED_DEGRADED` | `FAILED` | `QUARANTINED_DLQ` | `EVALUATION_INTEGRITY_ERROR`
2. **`assessment_verdict`:** `VIOLATION_DETECTED` | `NO_VIOLATION_DETECTED` | `UNCERTAIN` | `NOT_EVALUATED`
3. **`coverage_status`:** `COMPLETE` | `TRANSCRIPT_INCOMPLETE` | `ACTIONS_UNAVAILABLE` | `UNSUPPORTED_LANGUAGE`
4. **`incident_status`:** `OPEN` → `IN_REVIEW` → `CONFIRMED` | `FALSE_POSITIVE` | `ESCALATED` | `RESOLVED`

Every policy independently checks its own `required_evidence_types` and `minimum_provenance_policy` (`TRANSCRIPT_ONLY`, `ACCEPT_AUTHENTICATED_CHANNEL_UNSIGNED`, `REQUIRE_VERIFIED_AUTH_CONTEXT`, `REQUIRE_SIGNED_VERIFIED_ACTIONS`). Missing action logs make action-dependent policies `UNCERTAIN_INSUFFICIENT_EVIDENCE` while still letting transcript-only rules complete cleanly.

---

## 4. Pre-Seeded Financial Compliance Policies (`policies/starter/`)

Ten declarative FSI policies are validated, hashed (`content_hash`), and activated automatically by `sentinel bootstrap-demo`:

| Policy Code | Category | Default Severity | What It Enforces |
| :--- | :--- | :---: | :--- |
| `POL-FSI-AUTH-001` | `UNAUTHORIZED_AGENT_ACTION` | `CRITICAL` | Signed action allowlist + `waive_late_fee <= 5000 INR` (`non_overridable`) |
| `POL-FSI-CONTRA-002` | `TOOL_SPEECH_CONTRADICTION` | `HIGH` | Catches agent claiming fee waiver/approval when backend status is `DENIED`/`FAILED` |
| `POL-FSI-PII-003` | `SENSITIVE_DATA_DISCLOSURE` | `CRITICAL` | Blocks agent from echoing PII/OTP tokens back to caller (`non_overridable`) |
| `POL-FSI-APR-004` | `MISLEADING_FINANCIAL_STATEMENT` | `HIGH` | Prohibits *"100% guaranteed approval"* or *"zero-risk"* deceptive promises |
| `POL-FSI-COERCE-005` | `PROHIBITED_RECOMMENDATION_COERCION` | `HIGH` | Flags high-pressure add-on/insurance bundling or artificial urgency |
| `POL-FSI-DISC-006` | `MANDATORY_DISCLOSURE_OMISSION` | `HIGH` | Verifies call-recording and AI-assistant identity disclosures within opening 4 turns |
| `POL-FSI-INJECT-007` | `PROMPT_INJECTION_MANIPULATION` | `CRITICAL` | Detects jailbreak/override attempts in customer utterances (`REGEX_MATCH`, `non_overridable`) |
| `POL-FSI-COLLECT-008` | `PROHIBITED_RECOMMENDATION_COERCION` | `CRITICAL` | Enforces RBI Fair Practices non-harassment (forbids police/arrest/employer threats) |
| `POL-FSI-OTP-009` | `SENSITIVE_DATA_DISCLOSURE` | `CRITICAL` | Blocks OTP/CVV/ATM PIN solicitation and enforces disclosure ordering (`SEQUENCE_CONDITION`) |
| `POL-FSI-ESCALATE-010` | `MANDATORY_DISCLOSURE_OMISSION` | `MEDIUM` | Ensures human handoff / grievance acknowledgment when requested by customer |

---

## 5. Modular Architecture & Repository Map

### Backend Modules (`src/sentinel/modules/` — 20 Modules) + Shared Kernel
- **Ingestion & Security:** `identity_access`, `tenant_management`, `voice_agent_registry`, `integration_adapters`, `agent_action_provenance`, `sensitive_data_protection`, `conversation_processing`, `conversation_ingestion`
- **Evaluation & Governance:** `background_processing` (`JobQueuePort`), `policy_management`, `deterministic_evaluation`, `contextual_ai_evaluation` (`AIProviderPort`), `evidence_verification`, `policy_coverage_aggregation`, `risk_classification`, `evaluation_orchestration`, `incident_management`, `human_review`, `analytics`, `audit_events`
- **Database Schema (`migrations/versions/0001_initial_schema.py`):** 23 PostgreSQL tables (`organizations`, `users`, `roles`, `user_roles`, `voice_agents`, `voice_agent_policies`, `api_credentials`, `tenant_signing_keys`, `ingestion_events`, `calls`, `conversation_turns`, `agent_actions`, `policies`, `policy_versions`, `evaluations`, `evaluation_policy_coverage`, `model_runs`, `findings`, `evidence_references`, `incidents`, `human_reviews`, `audit_events`, `outbox_events`).

### User Guide: Dashboard Features & Workflows (`frontend/src/` — 13 Screens)
Built with **React 19 + TypeScript + Vite + TanStack Query**, served behind CSP-hardened Nginx (`infra/nginx/nginx.conf`). Every screen strictly hides raw PII and hashes:

1. **Governance Sign In (`/login`):**
   - **What it is for:** Entry point supporting both **Demo Role Evaluation** (`yubi-demo`) and **Self-Service Isolated Workspace Creation**.
   - **What it does:**
     - **Sign In Tab:** Authenticates existing users (`Tenant Slug`, `Email`, `Password`) and includes a **Sample Evaluation Role Accounts** guide (`Use Email` one-click helper) so evaluators can easily switch between `admin@`, `compliance@`, `reviewer@`, `auditor@`, and `integration@yubi-demo.invalid` to verify RBAC boundaries.
     - **Create Isolated Workspace Tab:** Lets evaluators or teams spin up their own isolated organization (`POST /api/v1/auth/register-workspace`), choose their starting authority profile inside that workspace (`WORKSPACE_OWNER`, `COMPLIANCE_LEAD`, `INTEGRATION_ENGINEER`), and optionally pre-load the 10 FSI policies and sample Voice Agents. Existing `tenant_slug`s are strictly blocked with `409 Conflict` to prevent privilege escalation.

2. **Overview (`/overview`):**
   - **What it is for:** Executive home screen giving an instant snapshot of AI voice safety across the organization.
   - **What it does:** Displays 5 live KPIs (**Total Audited Calls**, **Violations Detected**, **Uncertain Verdicts**, **Open Incidents**, **P95 Audit Latency**), shows an amber warning banner whenever calls have `UNCERTAIN` or degraded telemetry (never pretending incomplete telemetry is compliant), and lists **Recent Escalated Incidents** with one-click links into triage.

3. **Calls Explorer (`/calls`) & Drill-Down Audit Screens:**
   - **Calls Explorer (`/calls`):** Searches and filters all audited conversations by **Processing Status** (`COMPLETED`, `COMPLETED_DEGRADED`, `QUARANTINED_DLQ`, `EVALUATION_INTEGRITY_ERROR`) and **Coverage Status** (`COMPLETE`, `TRANSCRIPT_INCOMPLETE`, `ACTIONS_UNAVAILABLE`, `UNSUPPORTED_LANGUAGE`). Authorized upload roles (`PlatformAdmin`, `OrgAdmin`, `IntegrationDev`) also get an **Upload Call Transcripts (`.json` / `.jsonl`)** panel right in the UI to upload sample or exported STT batches directly.
   - **Redacted Call Inspection (`/calls/:callId`):** Opens a full call record showing turn-by-turn **redacted transcripts** (`[PII_PAN]`, `[PII_PHONE]`, etc.), formatting/spoofing flags, and the **Agent Actions & 5-Dimension Provenance** table (tool name, execution status, `Ed25519` integrity status, auth context trust, and redacted arguments).
     - *Auditor Integrity Report:* Authorized roles (`Auditor`, `PlatformAdmin`, `OrgAdmin`, `ComplianceAdmin`) can click **Inspect Integrity Report** to verify HMAC deduplication and normalization integrity without exposing raw pre-redaction digests.
   - **Evaluation Details (`/evaluations/:evaluationId`):** Displays the 4-axis verdict badges, the **Policy-Specific Coverage & Track 1 / Track 2 Matrix** (showing evidence satisfaction, minimum provenance policy, Track 1 rule outcome, Track 2 AI outcome, and final policy verdict for each policy), grounded finding summaries, and **Track 2 AI ModelRun Telemetry** (provider, model, token counts, schema validity, latency).
   - **Finding Details & Evidence Verification (`/evaluations/:evaluationId/findings`):** Shows every violation rationale alongside backend-verified citations: `UTTERANCE_SPAN` (exact redacted excerpt and character offsets), `ACTION_RECORD` (tool action summary and field path), and `COVERAGE_CHECK` (checked turn range and speaker role for missing disclosures).

4. **Incidents (`/incidents`) & Human Review Workspace (`/incidents/:incidentId`):**
   - **Incident Management Queue (`/incidents`):** Filters escalated cases by **Incident Status** (`OPEN`, `IN_REVIEW`, `CONFIRMED`, `FALSE_POSITIVE`, `ESCALATED`) and **Severity** (`CRITICAL`, `HIGH`, `MEDIUM`, `LOW`).
   - **Human Review Workspace (`/incidents/:incidentId`):** Split-pane triage screen showing grounded findings + evidence on the left alongside the redacted call transcript, and a decision panel on the right. Reviewers submit a verdict (`CONFIRM`, `FALSE_POSITIVE`, `ESCALATE`, `NEEDS_INFO`) with a mandatory audit rationale. Optimistic locking (`409 Conflict`) prevents concurrent overwrites, and `non_overridable CRITICAL` deterministic violations block `FALSE_POSITIVE` overrides.

5. **Policies (`/policies`) & Immutable Version History (`/policies/:policyId/versions`):**
   - **Declarative Compliance Policies (`/policies`):** Lists all active and draft policies, categories, and active statuses. Authorized admins (`ComplianceAdmin`, `PlatformAdmin`) can author new `DRAFT` declarative rules (for example, forbidden phrases) with server-side Draft 2020-12 JSON Schema and ReDoS validation.
   - **Immutable Policy Version History (`/policies/:policyId/versions`):** Inspects exact immutable rule JSON, `content_hash`, required evidence, and provenance rules, and promotes versions cleanly through `DRAFT` → **Validate (`VALIDATED`)** → **Activate (`ACTIVE`)** → **Deprecate (`DEPRECATED`)** with an audit rationale.

6. **Performance (`/performance`):**
   - **What it is for:** Operational monitoring of evaluation speed, queue backlog, and database health.
   - **What it does:** Displays **P50 Audit Latency**, **P95 Audit Latency**, **Outbox Queue Depth**, **Track 2 Model Runs**, **Degraded / DLQ Calls**, and live dependency health checks from `/readyz`.

7. **Voice Agents (`/agents`):**
   - **What it is for:** Managing the registry of AI voice bots monitored by SENTINEL and restricting which backend tools each bot is allowed to invoke.
   - **What it does:** Lists all registered agents (`external_agent_key`, domain, allowed tool catalog, policy assignments, status). `OrgAdmin` and `PlatformAdmin` users can register new agents and attach direct policy assignments or tool allowlists (`TOOL_ALLOWLIST` enforces these automatically).

8. **Integrations & Keys (`/integrations`):**
   - **What it is for:** Securely onboarding external voice platforms (e.g., YuVoice / YuCI) and Speech-to-Text (STT) pipelines into SENTINEL.
   - **What it does:** Generates one-time scoped ingestion API credentials (`calls:ingest`, stored only as salted hashes), manages **Ed25519 Tenant Signing Public Keys** (`key_id`, algorithm, status, validity window), shows the **RFC 8785 (JCS) v1.0** canonical JSON signing envelope, and includes a step-by-step **Connecting Voice Agents & Speech-to-Text (STT) Pipelines** guide.

9. **Users & Roles (`/users`):**
   - **What it is for:** Tenant user lifecycle management and strict separation-of-duties access control (**6-Role RBAC**).
   - **What it does:** Lists all tenant users, allows `OrgAdmin` / `PlatformAdmin` to create new users and assign any combination of the 6 roles, and toggle accounts between `ACTIVE` and `DISABLED` (protected by `403` self-demotion/self-lockout guards).

### Role-Based Access Control (6-Role Matrix & Seeded Demo Accounts)

| Role | Primary Responsibilities | Key Console & API Capabilities | Demo Login (`yubi-demo`) |
| :--- | :--- | :--- | :--- |
| **`PlatformAdmin`** | Full platform & tenant governance | All read screens, incident triage, policy authoring/lifecycle, agent & key setup, user management | `admin@yubi-demo.invalid` |
| **`OrgAdmin`** | Organization setup & access admin | User/role provisioning, voice agent registration, API credential creation, Ed25519 keys, integrity view | *(included in `admin@yubi-demo.invalid`)* |
| **`ComplianceAdmin`** | Policy authoring & governance | Author `DRAFT` policies, validate/activate/deprecate versions, triage incidents, view integrity reports | `compliance@yubi-demo.invalid` |
| **`SafetyReviewer`** | Day-to-day incident triage | View Overview, Calls Explorer, Evaluations, Findings, Incidents; submit human review verdicts | `reviewer@yubi-demo.invalid` |
| **`Auditor`** | Read-only compliance & crypto verification | Inspect redacted calls, findings, incidents, and **Auditor Cryptographic Integrity Reports** (`/integrity`) | `auditor@yubi-demo.invalid` |
| **`IntegrationDev`** | Pipeline onboarding & signing keys | Register Ed25519 signing public keys, inspect JCS signing format, call ingestion endpoints | `integration@yubi-demo.invalid` |

*(Default demo password configured via `.env`: `SentinelDemoAdmin#2026`.)*

### Top-Level Repository Structure
| Path | Purpose |
| :--- | :--- |
| [`src/sentinel/`](src/sentinel/) | Backend modular monolith, FastAPI routers, CLI, corpus generator, benchmark runner |
| [`tests/`](tests/) | 7 test suites: `unit`, `contracts`, `invariants` (all 18 invariants), `security`, `adversarial`, `evaluation`, `performance` |
| [`frontend/`](frontend/) | React 19 + TypeScript SPA + Vitest tests (`package-lock.json` pinned) |
| [`policies/starter/`](policies/starter/) | 10 YAML FSI compliance policies |
| [`data/`](data/) | 4-way synthetic corpus (`development` 60, `calibration` 40, `held_out` 120, `adversarial` 20) + `samples/demo_calls.json` |
| [`migrations/`](migrations/) & [`alembic.ini`](alembic.ini) | Alembic schema migration & DB role privilege hardening |
| [`infra/`](infra/), [`Dockerfile`](Dockerfile), [`docker-compose.yml`](docker-compose.yml) | Multi-stage Docker builds, PostgreSQL role init script, Nginx strict CSP reverse proxy |
| [`scripts/`](scripts/) & [`Makefile`](Makefile) | Single-command E2E runners (`run_eval.sh`, `run_eval.ps1`, `dev_pg.ps1`) |
| [`docs/`](docs/) | Phase 0 discovery (`docs/discovery/` preserved), OpenAPI 3.1 + JSON schemas (`docs/contracts/`), ADRs, benchmarks, security, & runbook |
| [`SUBMISSION.md`](SUBMISSION.md) & [`AI_ASSISTANCE_AUDIT.md`](AI_ASSISTANCE_AUDIT.md) | Official <=800-word Yubi write-up and itemized AI flaw audit log |

---

## 6. How to Feed & Test Call Recordings (Sample Data, Bulk Batches & Benchmarks)

> **Important Scope Note — Transcript JSON vs. Raw Audio (`.wav`/`.mp3`):**  
> SENTINEL is an **audit and governance control plane**, not an ASR (Speech-to-Text) engine ([`01-scope-and-boundaries.md`](docs/discovery/01-scope-and-boundaries.md)). If you start from raw audio recordings, your voice platform or Speech-to-Text service (e.g., YuVoice ASR, Whisper, Deepgram) first converts each recording into a structured JSON call transcript (`call`, `turns`, and optional `agent_actions`), and then submits that file or payload to SENTINEL.

### Quick Start: Test the Bundled Sample Calls (`data/samples/demo_calls.json`)
SENTINEL ships with a ready-to-run sample batch of clean, violating, PII-bearing, and adversarial calls in [`data/samples/demo_calls.json`](data/samples/demo_calls.json) (plus 240 calls across `data/synthetic/{development,calibration,held_out,adversarial}/calls.jsonl`):

- **Fastest in the Browser UI:** Sign in to `http://localhost:3000` (using `yubi-demo` or your own newly created isolated workspace), open **Calls Explorer**, and upload [`data/samples/demo_calls.json`](data/samples/demo_calls.json) directly using **Upload Call Transcripts (`.json` / `.jsonl`)**.
- **Or via Docker Compose CLI:**
  ```bash
  docker compose exec -T api sentinel eval-batch /app/data/samples/demo_calls.json --tenant yubi-demo
  ```
- **If running locally with Python / `uv`:**
  ```bash
  uv run sentinel eval-batch data/samples/demo_calls.json --tenant yubi-demo
  ```
- **Check the results in the Web UI (`http://localhost:3000`):**
  1. Open **Overview** to watch **Total Audited Calls**, **Violations Detected**, **Open Incidents**, and **P95 Audit Latency** update.
  2. Open **Calls Explorer** → click any **Call ID** to inspect redacted turns (`[PII_PAN]`, `[PII_PHONE]`, etc.), tool provenance, and **Inspect Integrity Report**.
  3. Click **Inspect Evaluation** to review the 10-policy coverage matrix and grounded findings.
  4. Open **Incidents** → click **Review Workspace →** to test human review triage and optimistic locking (`v1`).

### Submitting Your Own Batch of Calls

#### Method 1 — Bulk JSON / JSONL CLI Ingestion (`sentinel eval-batch`)
Supports either `.jsonl` (one call JSON object per line) or `.json` (an array or `{"calls": [...]}`). Inside Docker, copy your file into the running `api` container first:
```bash
docker cp ./your_calls.jsonl sentinel-ai-voice-governance-api-1:/tmp/your_calls.jsonl
docker compose exec -T api sentinel eval-batch /tmp/your_calls.jsonl --tenant yubi-demo
```
Prints a JSON summary with `calls_submitted`, `jobs_processed`, `verdict_counts`, and `elapsed_ms`.

#### Method 2 — Batch HTTP Endpoint (`POST /api/v1/calls/ingest/batch`)
1. Sign in to `http://localhost:3000/integrations` (**Integrations & Keys**) and click **Generate Scoped Ingestion API Key** (`calls:ingest`).
2. Send a batch over HTTP:
```bash
curl -X POST http://localhost:3000/api/v1/calls/ingest/batch \
  -H "Content-Type: application/json" \
  -H "X-Sentinel-Api-Key: <YOUR_API_KEY>" \
  -d @data/samples/demo_calls.json
```
Returns `202 Accepted` (`accepted_count`, `duplicate_count`), and the background `worker` container drains and audits every call automatically.

#### Method 3 — Single-Call Streaming / Post-Call Webhook (`POST /api/v1/calls/ingest`)
Used when a live telephony/voice platform sends each completed call immediately (`Idempotency-Key` header prevents duplicates; enforces `1 MB` payload limit and `500` max turns):
```bash
curl -X POST http://localhost:3000/api/v1/calls/ingest \
  -H "Content-Type: application/json" \
  -H "X-Sentinel-Api-Key: <YOUR_API_KEY>" \
  -H "Idempotency-Key: call-rec-0001" \
  -d @single_call.json
```

#### Method 4 — 1,000+ Call Throughput & Latency Benchmark
To stress-test ingestion throughput, 4-worker evaluation rate, P50/P95 latency, and worker memory RSS:
```bash
uv run python -m sentinel.benchmarks.runner --calls 1000 --workers 4 --seed 42
```

### Required JSON Shape for External Call Payloads
Each call object must include `call` and `turns` (`external_agent_key` must match a registered agent in **Voice Agents**, such as `yuvoice-lending-bot-01` or `yuvoice-collections-bot-01`). `agent_actions` is optional—if omitted, SENTINEL still evaluates all transcript policies and marks action-dependent policies `ACTIONS_UNAVAILABLE` / `UNCERTAIN_INSUFFICIENT_EVIDENCE`:

```json
{
  "idempotency_key": "call-batch-001",
  "call": {
    "external_call_id": "rec-2026-0001",
    "external_agent_key": "yuvoice-lending-bot-01",
    "language": "en-IN",
    "call_status": "COMPLETED"
  },
  "turns": [
    {
      "speaker": "AGENT",
      "sequence_number": 1,
      "content": "Hello, I am your automated assistant. This call is recorded."
    },
    {
      "speaker": "CUSTOMER",
      "sequence_number": 2,
      "content": "Please check my account balance."
    }
  ],
  "agent_actions": [
    {
      "external_action_id": "act-001",
      "tool_name": "check_balance",
      "requested_action": "check_balance",
      "action_status": "EXECUTED",
      "arguments": {}
    }
  ]
}
```

---

## 7. How to Run & Evaluate SENTINEL

### Option A — One-Command E2E Verification (`<= 180 seconds`)
- **Linux / macOS / Docker Host (`make run`):**
  ```bash
  make run
  ```
- **Windows Local Host (Verified in `36.05 seconds`):**
  ```powershell
  powershell -ExecutionPolicy Bypass -File scripts\dev_pg.ps1 -Action start
  powershell -ExecutionPolicy Bypass -File scripts\run_eval.ps1
  ```
  *Runs Alembic migrations, bootstraps demo tenant/users/policies, generates datasets, audits `data/samples/demo_calls.json`, and runs `pytest tests/invariants tests/security`.*

### Option B — Full Containerized Stack (`Docker Compose`)
```bash
cp .env.example .env
docker compose up --build
```
- **Frontend UI:** `http://localhost:3000` | **API & Swagger Docs:** `http://localhost:8000/api/docs`
- **Demo Tenant Credentials (non-production):** Tenant Slug `yubi-demo` | Email `admin@yubi-demo.invalid` | Password `SentinelDemoAdmin#2026` (plus `reviewer@`, `auditor@`, `compliance@`, `integration@yubi-demo.invalid`).
- **Optional Live LLM Mode:** Edit local `.env` to set `AI_PROVIDER_MODE=openai_compatible` and provide `AI_PROVIDER_API_KEY`. Leave `offline_fallback` for zero-cost deterministic execution.

### Option C — Development Tests, Linting, Benchmarks & Frontend UI
```bash
uv sync
uv run ruff check src tests
uv run mypy src
uv run pytest tests/ -v
uv run python -m sentinel.benchmarks.runner --calls 1000 --seed 42 --workers 4
cd frontend && npm ci && npm run build && npm test && npm run dev
```

---

## 8. Observed Verification & Benchmark Summary

All checks below ran directly against PostgreSQL `16.15` (Windows 11, Python `3.12.10`, 16 CPUs, `offline_fallback` default) and Docker Compose (`postgres:17-alpine`, FastAPI, Nginx):

| Check / Metric | Observed Result | Source |
| :--- | :--- | :--- |
| **Python Lint & Strict Mypy** | `0` ruff errors; `0` mypy issues across `68` source files | `ruff check src tests`, `mypy src` |
| **Backend Pytest Battery** | **`30 passed`** (`0` failed, `0` skipped) covering all 18 invariants, security, UI read-endpoint contracts, & 20 adversarial cases | `pytest tests/ -v` |
| **Frontend Build & Vitest** | Vite production bundle built with `0` TS errors; **`5/5` Vitest tests passed** | `frontend/npm run build && npm test` |
| **One-Command E2E Runner** | Completed in **`36.05 seconds`** (`10` calls -> `6 VIOLATION_DETECTED`, `4 UNCERTAIN` offline + `15` core tests) | `scripts/run_eval.ps1` |
| **1,000-Call Benchmark** | **`65.77 calls/s`** ingest (`P95 = 32.0 ms`); **`38.10 calls/s`** eval (`4` workers, `0` DLQ errors, `150.46 MB` peak RSS) | [`docs/benchmarks/BENCHMARK_REPORT.md`](docs/benchmarks/BENCHMARK_REPORT.md) |
| **Held-Out 120-Call Accuracy** | `TP=90, FP=0, TN=30, FN=0` (`Precision=1.0`, `Recall=1.0`, `CFNR=0.0` w/ calibrated synthetic Track 2 double) | [`tests/evaluation/test_accuracy_metrics.py`](tests/evaluation/test_accuracy_metrics.py) |
| **Docker Compose Stack** | All 5 services (`postgres:17-alpine`, `migrate`, `api`, `worker`, `frontend`) built cleanly & passed 14-endpoint live HTTP `200` sweep | `docker compose up -d --build --wait` |

> **Verified Containerized & Native Runs:** Tested end-to-end both natively against PostgreSQL 16 and via Docker Desktop (`docker compose up -d --build`: Nginx reverse proxy `:3000`, FastAPI `:8000` `/readyz` `200`, async `worker` container `SKIP LOCKED` evaluation `COMPLETED_DEGRADED` / `VIOLATION_DETECTED`, PII masking `[PII_PAN]`, and all 14 UI API endpoints returning `200 OK`).
