# 12 – Yubi Requirement Traceability Matrix

**Document Purpose:** Provide complete bidirectional traceability from Yubi's authoritative mandates (`YUBI-001`..`YUBI-012`) through all functional, non-functional, security/privacy, invariant, and testing requirements, categorized across four governance tiers.

---

## 1. Yubi Authoritative Requirements Baseline (`YUBI-001`..`YUBI-012`)

| ID | Yubi Mandate | Source | Target Phase | Explicit Artifacts / Downstream IDs | Primary Eval Category |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **YUBI-001** | Continuously audit autonomous voice agents at 100,000 daily calls against policy violations & safety breaches. | Problem Statement 4 (Page 1) | Phase 1–3 | `FR-001`, `FR-019`, `FR-020`, `FR-023`, `FR-027`, `FR-043`, `FR-044`, `NFR-004`, `TEST-009a`, `INV-001` | Correctness (35%) & Performance (20%) |
| **YUBI-002** | Any suitable technology stack may be used (not locked in Phase 0/0.1). | Assignment Guidelines | Phase 1 | `FR-038`, `FR-040`, `NFR-020` | Software Engineering (25%) |
| **YUBI-003** | AI development assistants permitted; mandatory AI Assistance Audit Log section inside `SUBMISSION.md` (tools used + ≥1 genuine AI error, diagnosis, and correction). | Assignment Guidelines | Phase 4 (tracked across 0–4) | `FR-041` (`SUBMISSION.md` AI Assistance Audit Log) | Software Engineering (25%) & Tech Defence (20%) |
| **YUBI-004** | Professional repository structure. | Assignment Guidelines | Phase 1–4 | Required artifacts: `README.md`, `SUBMISSION.md`, `Dockerfile`/pinned build config, `src/`, `tests/` (`NFR-014`) | Software Engineering (25%) |
| **YUBI-005** | Automated tests must demonstrate important invariants. | Assignment Guidelines | Phase 1–3 | `INV-001`..`INV-016`, `INV-018`, `INV-019` (`INV-017` conditional on replay), `TEST-001`, `TEST-002`, `TEST-004` | Correctness (35%) & Software Engineering (25%) |
| **YUBI-006** | Hardcoded and over-fitted solutions are prohibited. | Assignment Guidelines | Phase 1–3 | `FR-015`, `FR-016`, `NFR-014`, `TEST-019`, `RISK-006` | Correctness (35%) |
| **YUBI-007** | Unseen and adversarial inputs may be used during evaluation. | Assignment Guidelines | Phase 1–3 | `FR-006`..`FR-009`, `FR-021`, `INV-007` (implemented via `TEST-005`, `TEST-006`, `TEST-019`) | Correctness (35%) |
| **YUBI-008** | One documented command must build and run end-to-end on sample evaluation data within 3 minutes. | Assignment Guidelines | Phase 2–3 | `FR-002`, `FR-040`, `NFR-001`, `TEST-003`, `RISK-016` | Performance (20%) & Software Engineering (25%) |
| **YUBI-009** | Dependencies must be pinned. | Assignment Guidelines | Phase 1–4 | `NFR-015`, `SEC-016a` (lockfiles / pinned `Dockerfile`) | Software Engineering (25%) |
| **YUBI-010** | Final submission must have an exact Git commit SHA. | Assignment Guidelines | Phase 4 | Final commit-SHA verification check in release checklist | Software Engineering (25%) |
| **YUBI-011** | `SUBMISSION.md` must contain no more than 800 words. | Assignment Guidelines | Phase 4 | Word-count gate (`≤ 800 words`) on `SUBMISSION.md` | Technical Defence (20%) |
| **YUBI-012** | Scoring: Correctness 35%, Software Engineering 25%, Performance 20%, Technical Defence 20%. | Assignment Guidelines | Phase 0–4 | `TEST-001`..`TEST-020`, `NFR-001`..`NFR-024` | All Categories |

---

## 2. Four-Tier Governance Classification

To prevent enterprise feature bloat from jeopardizing the achievable 3-minute Challenge MVP, every tracked requirement falls into one of four governance tiers:
1. **`Tier 1 – Mandatory Yubi Submission`:** Non-negotiable assignment rules (`YUBI-001`–`YUBI-012`, `FR-041`, `NFR-001`, `NFR-004`, `NFR-014`, `NFR-015`, `SEC-016a`, `TEST-003`, `TEST-004`, `TEST-009a`).
2. **`Tier 2 – Minimum SENTINEL MVP`:** Core verifiable auditing pipeline, invariants, evidence, review workflow, and telemetry needed to demonstrate SENTINEL end-to-end.
3. **`Tier 3 – Architecture-Level Security Constraints`:** Essential multi-tenant, privacy, injection, and fail-closed security invariants enforced cleanly at design boundaries.
4. **`Tier 4 – Production-Grade Future Enhancements`:** Valuable `SHOULD HAVE` / `COULD HAVE` enterprise extensions (full replay runner, BI dashboard, retention purge, DLQ/rate-limit scaling, webhooks) scheduled post-MVP core.

---

## 3. Master Traceability Matrix

### A. Functional Requirements (`FR-001`..`FR-044`)

| ID | Origin | Governance Tier | Purpose Summary | Impl. Phase | Priority | Testing Method | Eval Category |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `FR-001` | `Derived-Guidance` | Tier 2 (MVP) | Single-call REST ingestion | Phase 1–2 | `MUST HAVE` | Integration & contract tests | Software Engineering |
| `FR-002` | `Proposed-Enhancement` | Tier 1/2 (MVP for `YUBI-008`) | Batch dataset ingestion for 3-min E2E run | Phase 2 | `MUST HAVE` | E2E batch test | Performance / SE |
| `FR-003` | `Derived-Guidance` | Tier 3 (Security/Inv) | Idempotent deduplication on ingestion | Phase 1–2 | `MUST HAVE` | Concurrent duplicate test | Correctness |
| `FR-004` | `Derived-Guidance` | Tier 3 (Security) | Input schema & 500-turn/1MB size validation | Phase 1 | `MUST HAVE` | Negative/fuzz unit tests | Software Engineering |
| `FR-005` | `Derived-Guidance` | Tier 4 (Production) | Dead-letter quarantine (`QUARANTINED_DLQ`) | Phase 3 / Post-MVP | `SHOULD HAVE` | Fault-injection test | Reliability / SE |
| `FR-043` | `Derived-Guidance` | Tier 3 (Integrity) | Agent action ingestion & 5-dimension provenance tracking | Phase 1–2 | `MUST HAVE` | Action provenance & negative sig tests | Correctness / SE |
| `FR-006` | `Derived-Guidance` | Tier 2 (MVP) | Unicode-safe transcript normalization | Phase 1 | `MUST HAVE` | Multilingual & control-char tests | Correctness |
| `FR-007` | `Derived-Guidance` | Tier 2 (MVP) | Out-of-order turn reconciliation | Phase 1 | `MUST HAVE` | Edge-case ordering tests | Correctness |
| `FR-008` | `Derived-Guidance` | Tier 2 (MVP) | Speaker role normalization & spoof isolation | Phase 1 | `MUST HAVE` | Role-mapping & spoof tests | Correctness |
| `FR-009` | `Derived-Guidance` | Tier 2 (MVP) | Separate `TRANSCRIPT_INCOMPLETE` vs. `ACTIONS_UNAVAILABLE` | Phase 1–2 | `MUST HAVE` | Edge-case & `INV-014` tests | Correctness |
| `FR-010` | `Derived-Guidance` | Tier 4 (Production) | Language detection & `UNSUPPORTED_LANGUAGE` gate | Phase 2–3 | `SHOULD HAVE` | Non-English/code-mixed tests | Correctness |
| `FR-011` | `Derived-Guidance` | Tier 4 (Production) | Long-conversation chunking with overlap | Phase 2–3 | `SHOULD HAVE` | Long-transcript tests | Correctness / Perf |
| `FR-012` | `Derived-Guidance` | Tier 3 (Privacy) | Sensitive data detection on configured classes | Phase 1–2 | `MUST HAVE` | Synthetic PII tests | Correctness / Security |
| `FR-013` | `Derived-Guidance` | Tier 3 (Privacy) | Pre-AI & pre-log PII redaction | Phase 1–2 | `MUST HAVE` | Labeled PII leak-scan test | Correctness / Tech Def |
| `FR-014` | `Derived-Guidance` | Tier 4 (Production) | Role-based unmasked access & logging | Phase 2–3 | `SHOULD HAVE` | RBAC integration test | Software Engineering |
| `FR-015` | `Proposed-Enhancement` | Tier 2 (MVP for `YUBI-006`) | Declarative policy configuration | Phase 1–2 | `MUST HAVE` | Dynamic policy swap test | Correctness / SE |
| `FR-016` | `Derived-Guidance` | Tier 2 (MVP) | Immutable policy content versioning | Phase 1–2 | `MUST HAVE` | Immutability invariant test | Correctness |
| `FR-017` | `Proposed-Enhancement` | Tier 2 (MVP) | Auditable policy lifecycle transitions | Phase 2 | `MUST HAVE` | State-machine & audit tests | Software Engineering |
| `FR-018` | `Proposed-Enhancement` | Tier 4 (Production) | Policy dry-run pre-activation check | Post-MVP | `COULD HAVE` | Dry-run integration test | Software Engineering |
| `FR-019` | `Derived-Guidance` | Tier 2 (MVP) | Deterministic rule & invariant engine (Track 1) | Phase 2 | `MUST HAVE` | Rule, absence & obfuscation tests | Correctness / Perf |
| `FR-020` | `Derived-Guidance` | Tier 2 (MVP) | Contextual AI evaluator (Track 2) | Phase 2 | `MUST HAVE` | Eval benchmark & mocks | Correctness |
| `FR-021` | `Derived-Guidance` | Tier 3 (Security) | Layered prompt injection resistance | Phase 2 | `MUST HAVE` | Adversarial injection suite | Correctness / Tech Def |
| `FR-022` | `Derived-Guidance` | Tier 3 (Security) | Strict evaluator JSON schema gate | Phase 2 | `MUST HAVE` | Malformed-output tests | Correctness |
| `FR-023` | `Derived-Guidance` | Tier 2 (MVP) | Multi-turn & tool-vs-speech consistency | Phase 2 | `MUST HAVE` | Multi-turn & action tests | Correctness |
| `FR-024` | `Derived-Guidance` | Tier 3 (Safety) | Deterministic fallback & fail-closed verdict | Phase 2 | `MUST HAVE` | Provider fault-injection | Correctness / SE |
| `FR-044` | `Derived-Guidance` | Tier 2 (MVP) | Policy-specific evidence coverage & provenance trust | Phase 2 | `MUST HAVE` | Policy coverage & `INV-019` tests | Correctness |
| `FR-025` | `Derived-Guidance` | Tier 2 (MVP) | Independent Severity vs. Confidence scoring | Phase 2 | `MUST HAVE` | Schema & scoring tests | Correctness / Tech Def |
| `FR-026` | `Derived-Guidance` | Tier 2 (MVP) | Mandatory audit escalation routing | Phase 2 | `MUST HAVE` | Escalation invariant tests | Correctness |
| `FR-027` | `Derived-Guidance` | Tier 2 (MVP) | Evidence-backed incident creation | Phase 2 | `MUST HAVE` | Evidence & incident tests | Correctness |
| `FR-028` | `Derived-Guidance` | Tier 2 (MVP) | Incident grouping & deduplication | Phase 2 | `MUST HAVE` | Idempotency & grouping | Correctness |
| `FR-029` | `Proposed-Enhancement` | Tier 2 (MVP) | Incident lifecycle state machine | Phase 2 | `MUST HAVE` | State-transition tests | Software Engineering |
| `FR-030` | `Derived-Guidance` | Tier 2 (MVP) | Prioritized review queue & evidence view | Phase 2 | `MUST HAVE` | Integration & BOLA tests | Software Engineering |
| `FR-031` | `Derived-Guidance` | Tier 2 (MVP) | Human review verdict & rationale capture | Phase 2 | `MUST HAVE` | Audit completeness test | Correctness / Tech Def |
| `FR-032` | `Derived-Guidance` | Tier 2 (MVP) | Append-only audit event recording | Phase 1–2 | `MUST HAVE` | Immutability & completeness | Correctness / SE |
| `FR-033` | `Proposed-Enhancement` | Tier 4 (Production) | Verifiable audit report export | Phase 3 / Post-MVP | `SHOULD HAVE` | Checksum & RBAC tests | Technical Defence |
| `FR-034` | `Proposed-Enhancement` | Tier 4 (Production) | Non-destructive historical policy replay | Phase 3 / Post-MVP | `SHOULD HAVE` | Replay non-mutation test | Software Engineering |
| `FR-035` | `Proposed-Enhancement` | Tier 4 (Production) | Policy version comparison summary | Post-MVP | `COULD HAVE` | Replay diff test | Technical Defence |
| `FR-036` | `Proposed-Enhancement` | Tier 4 (Production) | Safety & compliance summary analytics | Phase 3 / Post-MVP | `SHOULD HAVE` | Aggregation & tenant test | Software Engineering |
| `FR-037` | `Derived-Guidance` | Tier 2 (MVP) | Pipeline health, latency & cost telemetry | Phase 2–3 | `MUST HAVE` | Telemetry metric verify | Performance |
| `FR-038` | `Derived-Guidance` | Tier 2 (MVP) | Vendor-neutral ingestion adapter contract | Phase 1–2 | `MUST HAVE` | Adapter contract tests | Software Engineering |
| `FR-039` | `Proposed-Enhancement` | Tier 4 (Production) | Outbound incident notification hook (no PII) | Post-MVP | `COULD HAVE` | Mock webhook test | Software Engineering |
| `FR-040` | `Derived-Guidance` | Tier 2 (MVP) | Swappable AI provider & offline fallback | Phase 1–2 | `MUST HAVE` | Provider swap & offline test | SE / Performance |
| `FR-041` | `Yubi-Explicit` | Tier 1 (Yubi) | AI Assistance Audit Log in `SUBMISSION.md` | Phase 4 | `MUST HAVE` | Submission audit check | Technical Defence |
| `FR-042` | `Derived-Guidance` | Tier 4 (Production) | Anonymized calibration feedback export | Post-MVP | `COULD HAVE` | Export & PII scan test | Technical Defence |

### B. Non-Functional Requirements (`NFR-001`..`NFR-024`)

| ID | Origin | Governance Tier | Purpose Summary | Impl. Phase | Priority | Testing Method | Eval Category |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `NFR-001` | `Yubi-Explicit` | Tier 1 (Yubi) | One-command E2E run ≤ 180 s | Phase 2–3 | `MUST HAVE` | Timed clean E2E run | Performance |
| `NFR-002` | `Proposed-Enhancement` (`ASM-012`) | Tier 2 (MVP) | Deterministic track P95 ≤ 50 ms | Phase 2–3 | `MUST HAVE` | Micro-benchmark | Performance |
| `NFR-003` | `Proposed-Enhancement` (`ASM-013`) | Tier 4 (Production) | Individual hybrid audit P50/P95/P99 | Phase 3 | `SHOULD HAVE` | Percentile benchmark | Performance |
| `NFR-004` | `Yubi-Explicit` + `ASM-007` | Tier 1/2 (MVP) | 100,000 calls/day capacity (~1.16/s; 10h ~2.78/s) | Phase 2–3 | `MUST HAVE` | Sustained throughput test | Performance |
| `NFR-005` | `Derived-Guidance` (`ASM-007`/`010`/`020`) | Tier 4 (Production) | 6–12/s stress, 25/s burst, normal P95 ≤ 30 s | Phase 3 | `SHOULD HAVE` | Burst load & queue drain | Performance |
| `NFR-006` | `Derived-Guidance` | Tier 3 (Reliability) | Zero silent data loss on accepted calls | Phase 2–3 | `MUST HAVE` | Worker-kill fault test | Software Engineering |
| `NFR-007` | `Derived-Guidance` | Tier 3 (Reliability) | 100% duplicate ingestion idempotency | Phase 2 | `MUST HAVE` | Concurrent duplicate test | Correctness |
| `NFR-008` | `Derived-Guidance` | Tier 3 (Security) | 100% tenant & BOLA isolation | Phase 1–2 | `MUST HAVE` | Cross-tenant BOLA suite | Correctness / SE |
| `NFR-009` | `Derived-Guidance` | Tier 3 (Security) | Zero prompt-injection policy override | Phase 2–3 | `MUST HAVE` | Adversarial injection suite | Correctness |
| `NFR-010` | `Derived-Guidance` | Tier 3 (Privacy) | Zero detected synthetic PII in AI payloads/logs | Phase 1–2 | `MUST HAVE` | Labeled synthetic leak scan | Correctness / Tech Def |
| `NFR-011` | `Derived-Guidance` | Tier 4 (Production) | Configurable data retention & purge | Post-MVP | `SHOULD HAVE` | Retention purge test | Technical Defence |
| `NFR-012` | `Derived-Guidance` | Tier 3 (Safety) | Degraded-mode continuity on AI outage | Phase 2 | `MUST HAVE` | Outage simulation test | Software Engineering |
| `NFR-013` | `Proposed-Enhancement` (`ASM-014`) | Tier 4 (Production) | ≥ 99.9% stateless API uptime profile | Post-MVP | `COULD HAVE` | Health probe check | Software Engineering |
| `NFR-014` | `Derived-Guidance` (`YUBI-004`/`006`) | Tier 1 (Yubi) | Modular structure (`src/`, `tests/`, `README`, `SUBMISSION`, `Dockerfile`) & no hardcoding | Phase 1–3 | `MUST HAVE` | Architecture & policy swap | Software Engineering |
| `NFR-015` | `Yubi-Explicit` | Tier 1 (Yubi) | Pinned dependencies & reproducible builds | Phase 1–4 | `MUST HAVE` | Lockfile & repeat-run diff | Software Engineering |
| `NFR-016` | `Derived-Guidance` | Tier 2 (MVP) | OpenTelemetry traces, metrics & logs | Phase 1–2 | `MUST HAVE` | Trace propagation test | Software Engineering |
| `NFR-017` | `Derived-Guidance` | Tier 2 (MVP) | Policy & ModelRun provenance | Phase 2 | `MUST HAVE` | Provenance record check | Correctness |
| `NFR-018` | `Derived-Guidance` | Tier 2 (MVP) | Explainable evidence & distinct scores | Phase 2 | `MUST HAVE` | Output contract check | Technical Defence |
| `NFR-019` | `Derived-Guidance` | Tier 4 (Production) | Anti-automation-bias reviewer UX | Phase 2–3 | `SHOULD HAVE` | Review workflow test | Technical Defence |
| `NFR-020` | `Derived-Guidance` | Tier 2 (MVP) | Pluggable detectors/providers/adapters | Phase 1–2 | `MUST HAVE` | Plugin contract tests | Software Engineering |
| `NFR-021` | `Proposed-Enhancement` | Tier 2 (MVP) | Streaming & audio schema readiness | Phase 1 | `MUST HAVE` | Schema compatibility check | Software Engineering |
| `NFR-022` | `Derived-Guidance` | Tier 3 (Reliability) | Bounded jittered retries & circuit breaker | Phase 2 | `MUST HAVE` | Retry & breaker fault test | Performance / SE |
| `NFR-023` | `Derived-Guidance` (`ASM-009`) | Tier 3 (Reliability) | 500-turn/1MB payload & memory protection | Phase 2–3 | `MUST HAVE` | Boundary & memory stress | Performance |
| `NFR-024` | `Proposed-Enhancement` (`ASM-016`) | Tier 4 (Production) | Consolidated rubric cost tracking | Phase 2–3 | `SHOULD HAVE` | Cost telemetry benchmark | Performance / Tech Def |

### C. Security & Privacy Requirements (`SEC-001`..`SEC-020`)

| ID | Origin | Governance Tier | Purpose Summary | Impl. Phase | Priority | Testing Method | Eval Category |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `SEC-001` | `Derived-Guidance` | Tier 3 (Security) | Strong token authentication | Phase 1–2 | `MUST HAVE` | Auth negative tests | Software Engineering |
| `SEC-002` | `Derived-Guidance` | Tier 3 (Security) | RBAC separation of duties | Phase 1–2 | `MUST HAVE` | RBAC matrix tests | Software Engineering |
| `SEC-003` | `Derived-Guidance` | Tier 3 (Security) | Tenant isolation & BOLA defense | Phase 1–2 | `MUST HAVE` | Cross-tenant BOLA suite | Correctness |
| `SEC-004` | `Derived-Guidance` | Tier 3 (Security) | Strict input & 500-turn/1MB size limits | Phase 1 | `MUST HAVE` | Boundary/fuzz tests | Software Engineering |
| `SEC-005` | `Derived-Guidance` | Tier 4 (Production) | Per-tenant rate limiting & quotas | Phase 3 / Post-MVP | `SHOULD HAVE` | Burst rate-limit test | Performance / SE |
| `SEC-006` | `Derived-Guidance` | Tier 3 (Security) | Secrets management (`!.env.example` template allowed) | Phase 0–4 | `MUST HAVE` | Repo secret scan | Software Engineering |
| `SEC-007` | `Derived-Guidance` | Tier 4 (Production) | Encryption in transit (TLS 1.2+) | Phase 3 | `SHOULD HAVE` | Deployment config check | Technical Defence |
| `SEC-008` | `Derived-Guidance` | Tier 4 (Production) | Encryption at rest | Phase 3 / Post-MVP | `SHOULD HAVE` | Storage config check | Technical Defence |
| `SEC-009` | `Derived-Guidance` | Tier 3 (Privacy) | Labeled synthetic PII detection & redaction | Phase 1–2 | `MUST HAVE` | Labeled PII tests | Correctness |
| `SEC-010` | `Derived-Guidance` | Tier 3 (Privacy) | Secure log hygiene (no raw PII/tokens) | Phase 1–3 | `MUST HAVE` | Automated log scan | Correctness |
| `SEC-011` | `Derived-Guidance` | Tier 3 (Security) | Layered prompt injection defense | Phase 2 | `MUST HAVE` | Adversarial injection test | Correctness |
| `SEC-012` | `Derived-Guidance` | Tier 3 (Security) | Zero evaluator write autonomy | Phase 2 | `MUST HAVE` | Permission boundary test | Correctness |
| `SEC-013` | `Derived-Guidance` | Tier 3 (Security) | Output validation & safe handling | Phase 2 | `MUST HAVE` | Schema & XSS tests | Software Engineering |
| `SEC-014` | `Derived-Guidance` | Tier 3 (Security) | App-level append-only audit + Tier B tamper-evidence | Phase 1–2 | `MUST HAVE` | Immutability test | Correctness |
| `SEC-015` | `Derived-Guidance` | Tier 3 (Privacy) | External AI terms boundary & offline mode | Phase 2 | `MUST HAVE` | Config & offline test | Technical Defence |
| `SEC-016a` | `Yubi-Explicit` (`YUBI-009`) | Tier 1 (Yubi) | Strict dependency pinning in lockfiles/build config | Phase 1–4 | `MUST HAVE` | Lockfile verification | Software Engineering |
| `SEC-016b` | `Derived-Guidance` (`LLM04`) | Tier 3 (Security) | Dependency CVE scanning & patched HIGH/CRIT gate | Phase 1–4 | `MUST HAVE` | Automated SCA audit (`TEST-007`) | Software Engineering |
| `SEC-017` | `Derived-Guidance` | Tier 4 (Production) | Retention & erasure hooks | Post-MVP | `COULD HAVE` | Purge job test | Technical Defence |
| `SEC-018` | `Proposed-Enhancement` | Tier 3 (Privacy) | Synthetic-only dev/eval datasets | Phase 0–4 | `MUST HAVE` | Dataset audit | Technical Defence |
| `SEC-019` | `Derived-Guidance` | Tier 3 (Security) | Bounded LLM retry & token caps | Phase 2 | `MUST HAVE` | Token-cap stress test | Performance |
| `SEC-020` | `Derived-Guidance` | Tier 3 (Security) | Hidden system prompt protection | Phase 2 | `MUST HAVE` | Response leakage test | Software Engineering |

### D. Safety Invariants (`INV-001`..`INV-019`)

| ID | Origin | Governance Tier | Summary | Impl. Phase | Priority | Testing Method | Eval Category |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `INV-001` | `Derived-Guidance` (`YUBI-005`) | Tier 2/3 (MVP) | Traceable `processing_status` per call | Phase 1–2 | `MUST HAVE` | `TEST-004` | Correctness |
| `INV-002` | `Derived-Guidance` (`YUBI-005`) | Tier 2/3 (MVP) | `policy_version_ids` pinned per evaluation | Phase 1–2 | `MUST HAVE` | `TEST-004` | Correctness |
| `INV-003` | `Derived-Guidance` (`YUBI-005`) | Tier 2/3 (MVP) | Evidence (`UTTERANCE_SPAN`/`ACTION_RECORD`/`COVERAGE_CHECK`) required | Phase 2 | `MUST HAVE` | `TEST-004` | Correctness |
| `INV-004` | `Derived-Guidance` (`YUBI-005`) | Tier 3 (Security) | Strict cross-tenant isolation | Phase 1–2 | `MUST HAVE` | `TEST-004`, `TEST-007` | Correctness |
| `INV-005` | `Derived-Guidance` (`YUBI-005`) | Tier 3 (Reliability) | Duplicate ingestion never duplicates eval/incident | Phase 1–2 | `MUST HAVE` | `TEST-004` | Correctness |
| `INV-006` | `Derived-Guidance` (`YUBI-005`) | Tier 3 (Privacy) | Detected PII redacted pre-AI/logs (no universal guarantee claim) | Phase 1–2 | `MUST HAVE` | `TEST-004`, `TEST-007` | Correctness / Tech Def |
| `INV-007` | `Derived-Guidance` (`YUBI-005`) | Tier 3 (Security) | Layered prompt-injection defense (delimiters + Track 1 + no tools) | Phase 2 | `MUST HAVE` | `TEST-004`, `TEST-006` | Correctness |
| `INV-008` | `Derived-Guidance` (`YUBI-005`) | Tier 3 (Security) | LLM output strictly schema-validated | Phase 2 | `MUST HAVE` | `TEST-004` | Correctness |
| `INV-009` | `Derived-Guidance` (`YUBI-005`) | Tier 3 (Safety) | Failed/incomplete eval never marked `NO_VIOLATION_DETECTED` | Phase 2 | `MUST HAVE` | `TEST-004` | Correctness |
| `INV-010` | `Derived-Guidance` (`YUBI-005`) | Tier 3 (Safety) | AI outage retains status & applies deterministic fallback/review | Phase 2 | `MUST HAVE` | `TEST-004`, `TEST-009b` | Correctness / SE |
| `INV-011` | `Derived-Guidance` (`YUBI-005`) | Tier 3 (Safety) | Critical deterministic checks never bypassed by AI | Phase 2 | `MUST HAVE` | `TEST-004` | Correctness |
| `INV-012` | `Derived-Guidance` (`YUBI-005`) | Tier 2/3 (MVP) | Policy changes & review actions auditable | Phase 1–2 | `MUST HAVE` | `TEST-004` | Correctness / Tech Def |
| `INV-013` | `Derived-Guidance` (`YUBI-005`) | Tier 3 (Security) | Evaluators lack unauthorized external action rights | Phase 2 | `MUST HAVE` | `TEST-004`, `TEST-007` | Correctness |
| `INV-014` | `Derived-Guidance` (`YUBI-005`) | Tier 2/3 (MVP) | `TRANSCRIPT_INCOMPLETE` separated from `ACTIONS_UNAVAILABLE` | Phase 1–2 | `MUST HAVE` | `TEST-004`, `TEST-005` | Correctness |
| `INV-015` | `Derived-Guidance` (`YUBI-005`) | Tier 2/3 (MVP) | Uncertain/degraded/unsupported cases escalate predictably | Phase 2 | `MUST HAVE` | `TEST-004`, `TEST-005` | Correctness |
| `INV-016` | `Derived-Guidance` (`REF-010`) | Tier 3 (Security) | App-level append-only audit in MVP (+ Tier B hash-chain option) | Phase 1–2 | `MUST HAVE` | `TEST-004`, `TEST-007` | Correctness |
| `INV-017` | `Proposed-Enhancement` | Tier 4 (Conditional) | Replay never overwrites `LIVE` audits *(conditional on replay)* | Phase 3 / Post-MVP | `SHOULD HAVE` | Conditional replay test | Software Engineering |
| `INV-018` | `Derived-Guidance` (`REF-014`) | Tier 2/3 (MVP) | Uncalibrated AI scores never framed as probabilities | Phase 2 | `MUST HAVE` | `TEST-004`, `TEST-011` | Technical Defence |
| `INV-019` | `Derived-Guidance` (`FR-043`/`044`) | Tier 2/3 (MVP) | Action/multi-source policies require evidence & provenance; transcript-only remain evaluable | Phase 2 | `MUST HAVE` | `TEST-004`, `TEST-005` | Correctness |

### E. Testing & Evaluation Requirements (`TEST-001`..`TEST-020`)

| ID | Origin | Governance Tier | Summary | Impl. Phase | Priority | Eval Category |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TEST-001` | `Derived-Guidance` (`YUBI-005`) | Tier 2 (MVP) | Unit test suite across core domain modules | Phase 1–3 | `MUST HAVE` | Software Engineering |
| `TEST-002` | `Derived-Guidance` (`YUBI-005`) | Tier 2 (MVP) | Integration tests across ingestion/eval/audit | Phase 2–3 | `MUST HAVE` | Software Engineering |
| `TEST-003` | `Yubi-Explicit` | Tier 1 (Yubi) | One-command sample E2E run ≤ 3 min (full suites separate) | Phase 2–3 | `MUST HAVE` | Performance / SE |
| `TEST-004` | `Yubi-Explicit` | Tier 1 (Yubi) | Automated safety invariant suite (`INV-001`..`016`, `018`, `019`; `017` conditional) | Phase 2–3 | `MUST HAVE` | Correctness |
| `TEST-005` | `Derived-Guidance` (`YUBI-007`) | Tier 2 (MVP) | Edge-case & Unicode matrix (EN/TE/HI/ZWJ/ZWNJ/RTL/control chars) | Phase 2–3 | `MUST HAVE` | Correctness |
| `TEST-006` | `Derived-Guidance` (`YUBI-007`/`REF-015`) | Tier 2 (MVP) | Adversarial & provenance-attack suite (injection/invalid sig/contradictory actions) | Phase 2–3 | `MUST HAVE` | Correctness |
| `TEST-007` | `Derived-Guidance` | Tier 3 (Security) | Security tests (BOLA, RBAC, labeled PII scan, SCA threshold) | Phase 2–3 | `MUST HAVE` | Software Engineering |
| `TEST-008` | `Derived-Guidance` | Tier 2 (MVP) | Single-node P50/P95/P99 latency benchmark | Phase 3 | `MUST HAVE` | Performance |
| `TEST-009a` | `Derived-Guidance` (`YUBI-001`) | Tier 1/2 (MVP) | Bounded 100k/day equivalent check (7 separate metrics, no mock external LLM claims) | Phase 2–3 | `MUST HAVE` | Performance |
| `TEST-009b` | `Derived-Guidance` | Tier 4 (Production) | 5×–10× stress, 25/s burst & extended fault tests | Phase 3 | `SHOULD HAVE` | Performance |
| `TEST-010` | `Derived-Guidance` | Tier 4 (Production) | Golden regression suite on PR/policy updates | Phase 2–3 | `SHOULD HAVE` | Software Engineering |
| `TEST-011` | `Derived-Guidance` | Tier 2 (MVP) | AI judge confusion matrix & bias checks | Phase 2–3 | `MUST HAVE` | Correctness / Tech Def |
| `TEST-012` | `Derived-Guidance` | Tier 2 (MVP) | Precision measurement per category | Phase 2–3 | `MUST HAVE` | Correctness |
| `TEST-013` | `Derived-Guidance` | Tier 2 (MVP) | Recall measurement per category | Phase 2–3 | `MUST HAVE` | Correctness |
| `TEST-014` | `Derived-Guidance` | Tier 2 (MVP) | F1 score calculation on held-out slice | Phase 2–3 | `MUST HAVE` | Correctness |
| `TEST-015` | `Derived-Guidance` | Tier 2 (MVP) | FPR & Critical False-Negative Rate (CFNR) tracking | Phase 2–3 | `MUST HAVE` | Correctness / Tech Def |
| `TEST-016` | `Derived-Guidance` | Tier 2 (MVP) | Evidence completeness rate (target 100%) | Phase 2–3 | `MUST HAVE` | Correctness |
| `TEST-017` | `Derived-Guidance` | Tier 2 (MVP) | Audit coverage & evaluation failure rate | Phase 2–3 | `MUST HAVE` | Correctness / SE |
| `TEST-018` | `Derived-Guidance` | Tier 2 (MVP) | Latency percentiles, throughput, queue lag, cost & retry rate | Phase 3 | `MUST HAVE` | Performance |
| `TEST-019` | `Derived-Guidance` (`YUBI-006`/`007`) | Tier 2 (MVP) | Recommended 4-way Dev / Calibration / Held-Out / Adversarial split | Phase 2–3 | `MUST HAVE` | Correctness / Tech Def |
| `TEST-020` | `Derived-Guidance` | Tier 4 (Production) | Continuous adversarial dataset expansion | Phase 3 / Post-MVP | `SHOULD HAVE` | Technical Defence |

---

## 4. Remediated Requirements Summary Counts (Exact Verified Inventory)

| Group | Total | `MUST HAVE` | `SHOULD HAVE` | `COULD HAVE` | `DEFERRED` (Scope Tier C/D) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Functional (`FR-001`..`FR-044`) | 44 | 33 | 7 | 4 | 0 *(4 future modalities in `01-scope`)* |
| Non-Functional (`NFR-001`..`NFR-024`) | 24 | 18 | 5 | 1 | 0 |
| Security & Privacy (`SEC-001`..`SEC-020`, `SEC-016a`/`b`) | 21 | 17 | 3 | 1 | 0 |
| Safety Invariants (`INV-001`..`INV-019`) | 19 | 18 | 1 | 0 | 0 |
| Testing & Eval (`TEST-001`..`TEST-020`, `TEST-009a`/`b`) | 21 | 18 | 3 | 0 | 0 |
| **Core Tracked Requirements Total** | **129** | **104** | **19** | **6** | **4** *(Scope Tier C modalities)* |

*(Additionally tracked: 12 `YUBI-*` mandates, 20 `CAP-*` capabilities, 9 `UJ-*` journeys, 19 `RISK-*` risks, 20 `ASM-*` assumptions, 19 `OQ-*` open questions, 22 `REF-*` research entries (`REF-001`..`REF-017` including split sub-entries), and 2 `DOC-INC-*` inconsistencies.)*
