# 12 – Yubi Requirement Traceability Matrix

**Document Purpose:** Establish complete bidirectional traceability from Yubi's authoritative requirements (`YUBI-001`..`YUBI-012`) through every functional (`FR-001`..`FR-042`), non-functional (`NFR-001`..`NFR-024`), security/privacy (`SEC-001`..`SEC-020`), invariant (`INV-001`..`INV-018`), testing (`TEST-001`..`TEST-020`), and risk (`RISK-001`..`RISK-018`) identifier.

---

## 1. Yubi Authoritative Requirements Baseline (`YUBI-001`..`YUBI-012`)

| ID | Yubi Mandate | Source | Target Phase | Mapped Downstream IDs | Primary Eval Category |
| :--- | :--- | :--- | :--- | :--- | :--- |
| **YUBI-001** | Continuously audit autonomous voice agents at 100,000 daily calls against policy violations & safety breaches. | Problem Statement 4 (Page 1) | Phase 1–3 (MVP) | `FR-001`, `FR-015`, `FR-019`, `FR-020`, `FR-027`, `NFR-004`, `NFR-005`, `INV-001` | Correctness (35%) & Performance (20%) |
| **YUBI-002** | Any suitable technology stack may be used (do not lock prematurely in Phase 0). | Assignment Guidelines | Phase 1 | `FR-038`, `FR-040`, `NFR-020` | Software Engineering (25%) |
| **YUBI-003** | AI development assistants permitted; mandatory AI assistance audit log. | Assignment Guidelines | Phase 0–4 | `FR-041` | Software Engineering (25%) & Tech Defence (20%) |
| **YUBI-004** | Professional repository structure. | Assignment Guidelines | Phase 0–4 | `NFR-014` | Software Engineering (25%) |
| **YUBI-005** | Automated tests must demonstrate important invariants. | Assignment Guidelines | Phase 1–3 | `INV-001`..`INV-018`, `TEST-004` | Correctness (35%) & Software Engineering (25%) |
| **YUBI-006** | Hardcoded and over-fitted solutions are prohibited. | Assignment Guidelines | Phase 1–3 | `FR-015`, `FR-016`, `NFR-014`, `TEST-019`, `RISK-006` | Correctness (35%) |
| **YUBI-007** | Unseen and adversarial inputs may be used during evaluation. | Assignment Guidelines | Phase 1–3 | `FR-006`..`FR-011`, `FR-021`, `INV-007`, `TEST-005`, `TEST-006`, `TEST-019`, `TEST-020` | Correctness (35%) |
| **YUBI-008** | One documented command must build and run end-to-end on sample evaluation data within 3 minutes. | Assignment Guidelines | Phase 2–3 | `FR-002`, `FR-040`, `NFR-001`, `TEST-003`, `RISK-016` | Performance (20%) & Software Engineering (25%) |
| **YUBI-009** | Dependencies must be pinned. | Assignment Guidelines | Phase 1–3 | `NFR-015`, `SEC-016` | Software Engineering (25%) |
| **YUBI-010** | Final submission must have an exact Git commit SHA. | Assignment Guidelines | Phase 4 | Release checklist (git hygiene) | Software Engineering (25%) |
| **YUBI-011** | `SUBMISSION.md` must contain no more than 800 words. | Assignment Guidelines | Phase 4 | Release checklist (`SUBMISSION.md`) | Technical Defence (20%) |
| **YUBI-012** | Scoring: Correctness 35%, Software Engineering 25%, Performance 20%, Technical Defence 20%. | Assignment Guidelines | Phase 0–4 | `TEST-001`..`TEST-020`, `NFR-001`..`NFR-024` | All Categories |

---

## 2. Master Traceability Matrix (All Core Requirements)

**Implementation Phases:** `Phase 0` (Discovery/Governance), `Phase 1` (Architecture & Core Foundation), `Phase 2` (MVP Detection, Evaluation & E2E Runner), `Phase 3` (Hardening, Scale Benchmarks & Adversarial Verification), `Phase 4` (Final Audit & Submission), `Post-MVP` (Tier B Enhancements).

### A. Functional Requirements (`FR-001`..`FR-042`)

| ID | Source / Origin | Purpose Summary | Impl. Phase | Priority | Acceptance Ref | Testing Method | Eval Category |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `FR-001` | `YUBI-001` / `Derived-Guidance` | Single-call REST ingestion | Phase 1–2 | `MUST HAVE` | `03-functional` | Integration & contract tests | Software Engineering |
| `FR-002` | `YUBI-008` / `Yubi-Explicit` | Batch dataset ingestion for 3-min E2E run | Phase 2 | `MUST HAVE` | `03-functional` | E2E batch test | Performance / SE |
| `FR-003` | `INV-005` / `Derived-Guidance` | Idempotent deduplication on ingestion | Phase 1–2 | `MUST HAVE` | `03-functional` | Concurrent duplicate test | Correctness |
| `FR-004` | `REF-004` / `Derived-Guidance` | Input schema & payload size validation | Phase 1 | `MUST HAVE` | `03-functional` | Negative/fuzz unit tests | Software Engineering |
| `FR-005` | `REF-016` / `Derived-Guidance` | Dead-letter quarantine on poison pills | Phase 2 | `MUST HAVE` | `03-functional` | Fault-injection test | Reliability / SE |
| `FR-006` | `YUBI-007` / `Derived-Guidance` | Canonical transcript normalization | Phase 1 | `MUST HAVE` | `03-functional` | Unicode/control-char tests | Correctness |
| `FR-007` | `REF-016` / `Derived-Guidance` | Out-of-order turn reconciliation | Phase 1 | `MUST HAVE` | `03-functional` | Edge-case ordering tests | Correctness |
| `FR-008` | `YUBI-007` / `Derived-Guidance` | Speaker role normalization & spoof isolation | Phase 1 | `MUST HAVE` | `03-functional` | Role-mapping & spoof tests | Correctness |
| `FR-009` | `INV-014` / `Derived-Guidance` | Completeness & empty-call detection | Phase 1–2 | `MUST HAVE` | `03-functional` | Empty/truncated call tests | Correctness |
| `FR-010` | `INV-015` / `Derived-Guidance` | Language detection & unsupported gate | Phase 2 | `SHOULD HAVE` | `03-functional` | Code-mixed/non-EN tests | Correctness |
| `FR-011` | `YUBI-007` / `Derived-Guidance` | Long-conversation chunking with overlap | Phase 2 | `MUST HAVE` | `03-functional` | Long-transcript tests | Correctness / Perf |
| `FR-012` | `REF-006` / `Derived-Guidance` | PII & financial secret detection | Phase 1–2 | `MUST HAVE` | `03-functional` | Synthetic PII benchmark | Correctness / Security |
| `FR-013` | `INV-006` / `Derived-Guidance` | Pre-AI & pre-log PII redaction | Phase 1–2 | `MUST HAVE` | `03-functional` | Secret-leakage scan test | Correctness / Tech Def |
| `FR-014` | `REF-010` / `Derived-Guidance` | Role-based unmasked access & logging | Phase 2 | `SHOULD HAVE` | `03-functional` | RBAC integration test | Software Engineering |
| `FR-015` | `YUBI-006` / `Yubi-Explicit` | Declarative dynamic policy definition | Phase 1–2 | `MUST HAVE` | `03-functional` | Dynamic policy swap test | Correctness / SE |
| `FR-016` | `INV-002` / `Derived-Guidance` | Immutable policy versioning | Phase 1–2 | `MUST HAVE` | `03-functional` | Immutability invariant test | Correctness |
| `FR-017` | `Proposed-Enhancement` | Policy lifecycle (`DRAFT`..`ARCHIVED`) | Phase 2 | `MUST HAVE` | `03-functional` | State-machine tests | Software Engineering |
| `FR-018` | `Proposed-Enhancement` | Policy dry-run pre-activation check | Post-MVP | `SHOULD HAVE` | `03-functional` | Dry-run integration test | Software Engineering |
| `FR-019` | `INV-011` / `Derived-Guidance` | Deterministic rule engine (Track 1) | Phase 2 | `MUST HAVE` | `03-functional` | Rule & adversarial tests | Correctness / Perf |
| `FR-020` | `YUBI-001` / `Derived-Guidance` | Contextual AI evaluator (Track 2) | Phase 2 | `MUST HAVE` | `03-functional` | Eval benchmark & mocks | Correctness |
| `FR-021` | `INV-007` / `Derived-Guidance` | Prompt-injection data isolation framing | Phase 2 | `MUST HAVE` | `03-functional` | Adversarial injection suite | Correctness / Tech Def |
| `FR-022` | `INV-008` / `Derived-Guidance` | Strict evaluator JSON schema gate | Phase 2 | `MUST HAVE` | `03-functional` | Malformed-output tests | Correctness |
| `FR-023` | `REF-005` / `Derived-Guidance` | Multi-turn & tool-vs-speech correlation | Phase 2 | `MUST HAVE` | `03-functional` | Multi-turn & action tests | Correctness |
| `FR-024` | `INV-009`..`011` / `Derived-Guidance` | Deterministic fallback & honest failure | Phase 2 | `MUST HAVE` | `03-functional` | Provider fault-injection | Correctness / SE |
| `FR-025` | `REF-014` / `Derived-Guidance` | Independent Severity vs. Confidence scoring | Phase 2 | `MUST HAVE` | `03-functional` | Schema & scoring tests | Correctness / Tech Def |
| `FR-026` | `INV-015` / `Derived-Guidance` | Mandatory escalation routing | Phase 2 | `MUST HAVE` | `03-functional` | Escalation invariant tests | Correctness |
| `FR-027` | `INV-003` / `Derived-Guidance` | Evidence-backed incident creation | Phase 2 | `MUST HAVE` | `03-functional` | Evidence & incident tests | Correctness |
| `FR-028` | `INV-005` / `Derived-Guidance` | Incident grouping & deduplication | Phase 2 | `MUST HAVE` | `03-functional` | Idempotency & grouping | Correctness |
| `FR-029` | `Proposed-Enhancement` | Incident lifecycle state machine | Phase 2 | `MUST HAVE` | `03-functional` | State-transition tests | Software Engineering |
| `FR-030` | `REF-012` / `Derived-Guidance` | Prioritized review queue & evidence view | Phase 2 | `MUST HAVE` | `03-functional` | Integration & BOLA tests | Software Engineering |
| `FR-031` | `INV-012` / `Derived-Guidance` | Human review verdict & rationale capture | Phase 2 | `MUST HAVE` | `03-functional` | Audit completeness test | Correctness / Tech Def |
| `FR-032` | `REF-010` / `Derived-Guidance` | Append-only audit event recording | Phase 1–2 | `MUST HAVE` | `03-functional` | Immutability & completeness | Correctness / SE |
| `FR-033` | `Proposed-Enhancement` | Verifiable audit report export | Phase 3 / Post-MVP | `SHOULD HAVE` | `03-functional` | Checksum & RBAC tests | Technical Defence |
| `FR-034` | `INV-017` / `Proposed-Enhancement` | Non-destructive historical policy replay | Phase 3 / Post-MVP | `SHOULD HAVE` | `03-functional` | Replay non-mutation test | Software Engineering |
| `FR-035` | `Proposed-Enhancement` | Policy version comparison summary | Post-MVP | `COULD HAVE` | `03-functional` | Replay diff test | Technical Defence |
| `FR-036` | `Proposed-Enhancement` | Governance & violation analytics | Phase 3 / Post-MVP | `SHOULD HAVE` | `03-functional` | Aggregation & tenant test | Software Engineering |
| `FR-037` | `YUBI-001` / `Derived-Guidance` | Pipeline health, latency & cost telemetry | Phase 2–3 | `MUST HAVE` | `03-functional` | Telemetry metric verify | Performance |
| `FR-038` | `YUBI-002` / `Derived-Guidance` | Vendor-neutral ingestion adapter contract | Phase 1–2 | `MUST HAVE` | `03-functional` | Adapter contract tests | Software Engineering |
| `FR-039` | `Proposed-Enhancement` | Outbound incident webhook (no PII) | Post-MVP | `COULD HAVE` | `03-functional` | Mock webhook test | Software Engineering |
| `FR-040` | `YUBI-008` / `Derived-Guidance` | Swappable AI provider + offline fallback | Phase 1–2 | `MUST HAVE` | `03-functional` | Provider swap & offline test | SE / Performance |
| `FR-041` | `YUBI-003` / `Yubi-Explicit` | AI assistance audit log governance | Phase 0–4 | `MUST HAVE` | `03-functional` | Documentation audit | Technical Defence |
| `FR-042` | `REF-014` / `Derived-Guidance` | Anonymized calibration feedback export | Post-MVP | `COULD HAVE` | `03-functional` | Export & PII scan test | Technical Defence |

### B. Non-Functional Requirements (`NFR-001`..`NFR-024`)

| ID | Source / Origin | Purpose Summary | Impl. Phase | Priority | Acceptance Ref | Testing Method | Eval Category |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `NFR-001` | `YUBI-008` (`Yubi-Explicit`) | One-command E2E run ≤ 180 s | Phase 2–3 | `MUST HAVE` | `04-nfr` | Timed E2E clean run | Performance |
| `NFR-002` | `ASM-012` (`Proposed`/`Assumption`) | Deterministic track P95 ≤ 50 ms | Phase 2–3 | `MUST HAVE` | `04-nfr` | Micro-benchmark | Performance |
| `NFR-003` | `ASM-013` (`Proposed`/`Assumption`) | Individual hybrid audit P50/P95/P99 | Phase 3 | `SHOULD HAVE` | `04-nfr` | Latency benchmark | Performance |
| `NFR-004` | `YUBI-001` (`Yubi-Explicit`) | Sustained 100,000 calls/day capacity | Phase 2–3 | `MUST HAVE` | `04-nfr` | Sustained stream load test | Performance |
| `NFR-005` | `ASM-007` (`Derived`/`Assumption`) | Peak burst headroom & backpressure | Phase 3 | `MUST HAVE` | `04-nfr` | Burst load & queue drain | Performance |
| `NFR-006` | `INV-001` (`Derived-Guidance`) | Zero silent data loss on accepted calls | Phase 2–3 | `MUST HAVE` | `04-nfr` | Worker-kill chaos test | Software Engineering |
| `NFR-007` | `INV-005` (`Derived-Guidance`) | 100% duplicate ingestion idempotency | Phase 2 | `MUST HAVE` | `04-nfr` | Concurrent duplicate test | Correctness |
| `NFR-008` | `INV-004` (`Derived-Guidance`) | 100% tenant & BOLA isolation | Phase 1–2 | `MUST HAVE` | `04-nfr` | Cross-tenant BOLA suite | Correctness / SE |
| `NFR-009` | `INV-007`, `013` (`Derived-Guidance`) | Zero prompt-injection policy override | Phase 2–3 | `MUST HAVE` | `04-nfr` | Adversarial injection suite | Correctness |
| `NFR-010` | `INV-006` (`Derived-Guidance`) | Zero raw PII in external AI or logs | Phase 1–2 | `MUST HAVE` | `04-nfr` | Log & payload secret scan | Correctness / Tech Def |
| `NFR-011` | `REF-006` (`Derived-Guidance`) | Configurable data retention & purge | Post-MVP | `SHOULD HAVE` | `04-nfr` | Retention purge test | Technical Defence |
| `NFR-012` | `INV-010`, `011` (`Derived-Guidance`) | Degraded-mode continuity on AI outage | Phase 2 | `MUST HAVE` | `04-nfr` | Outage simulation test | Software Engineering |
| `NFR-013` | `ASM-014` (`Proposed`/`Assumption`) | ≥ 99.9% stateless API uptime profile | Post-MVP | `COULD HAVE` | `04-nfr` | Health probe & restart test | Software Engineering |
| `NFR-014` | `YUBI-004`, `006` (`Yubi-Explicit`) | Modular structure & zero hardcoding | Phase 1–3 | `MUST HAVE` | `04-nfr` | Architecture & policy swap | Software Engineering |
| `NFR-015` | `YUBI-009` (`Yubi-Explicit`) | Pinned deps & reproducible builds | Phase 1–4 | `MUST HAVE` | `04-nfr` | Lockfile & repeat-run diff | Software Engineering |
| `NFR-016` | `REF-007` (`Derived-Guidance`) | OpenTelemetry traces, metrics & logs | Phase 1–2 | `MUST HAVE` | `04-nfr` | Trace propagation test | Software Engineering |
| `NFR-017` | `REF-008` (`Derived-Guidance`) | GenAI ModelRun & policy provenance | Phase 2 | `MUST HAVE` | `04-nfr` | Provenance record check | Correctness |
| `NFR-018` | `REF-002` (`Derived-Guidance`) | Explainable evidence & distinct scores | Phase 2 | `MUST HAVE` | `04-nfr` | Output contract check | Technical Defence |
| `NFR-019` | `REF-012` (`Derived-Guidance`) | Anti-automation-bias reviewer UX | Phase 2–3 | `SHOULD HAVE` | `04-nfr` | Review workflow test | Technical Defence |
| `NFR-020` | `YUBI-002` (`Derived-Guidance`) | Pluggable detectors/providers/adapters | Phase 1–2 | `MUST HAVE` | `04-nfr` | Plugin contract tests | Software Engineering |
| `NFR-021` | `OQ-001`..`003` (`Proposed-Enhancement`) | Streaming & audio schema readiness | Phase 1 | `MUST HAVE` | `04-nfr` | Schema compatibility check | Software Engineering |
| `NFR-022` | `INV-010` (`Derived-Guidance`) | Bounded jittered retries & circuit breaker | Phase 2 | `MUST HAVE` | `04-nfr` | Retry & breaker fault test | Performance / SE |
| `NFR-023` | `REF-016` (`Derived-Guidance`) | Backpressure & memory-bound safety | Phase 2–3 | `MUST HAVE` | `04-nfr` | Memory stress test | Performance |
| `NFR-024` | `ASM-016` (`Proposed-Enhancement`) | Bounded & tracked cost per call | Phase 2–3 | `SHOULD HAVE` | `04-nfr` | Cost telemetry benchmark | Performance / Tech Def |

### C. Security & Privacy Requirements (`SEC-001`..`SEC-020`)

| ID | Source / Origin | Purpose Summary | Impl. Phase | Priority | Acceptance Ref | Testing Method | Eval Category |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `SEC-001` | `Derived-Guidance` | Strong token authentication | Phase 1–2 | `MUST HAVE` | `07-security` | Auth negative tests | Software Engineering |
| `SEC-002` | `Derived-Guidance` | RBAC separation of duties | Phase 1–2 | `MUST HAVE` | `07-security` | RBAC matrix tests | Software Engineering |
| `SEC-003` | `REF-009` (`Derived-Guidance`) | Tenant isolation & BOLA defense | Phase 1–2 | `MUST HAVE` | `07-security` | Cross-tenant BOLA suite | Correctness |
| `SEC-004` | `REF-004` (`Derived-Guidance`) | Strict input & size limits | Phase 1 | `MUST HAVE` | `07-security` | Boundary/fuzz tests | Software Engineering |
| `SEC-005` | `REF-004` (`Derived-Guidance`) | Rate limiting & quota protection | Phase 2 | `MUST HAVE` | `07-security` | Burst rate-limit test | Performance / SE |
| `SEC-006` | `Yubi-Explicit`/`Derived` | Secrets management (0 secrets in Git) | Phase 0–4 | `MUST HAVE` | `07-security` | Repo secret scan | Software Engineering |
| `SEC-007` | `Derived-Guidance` | Encryption in transit (TLS 1.2+) | Phase 3 | `MUST HAVE` | `07-security` | Deployment config check | Technical Defence |
| `SEC-008` | `Derived-Guidance` | Encryption at rest | Phase 3 / Post-MVP | `SHOULD HAVE` | `07-security` | Storage config check | Technical Defence |
| `SEC-009` | `REF-006` (`Derived-Guidance`) | PII detection & minimization | Phase 1–2 | `MUST HAVE` | `07-security` | Redaction unit tests | Correctness |
| `SEC-010` | `REF-010` (`Derived-Guidance`) | Secure log hygiene (no PII/tokens) | Phase 1–3 | `MUST HAVE` | `07-security` | Automated log scan | Correctness |
| `SEC-011` | `REF-004` (`Derived-Guidance`) | Prompt injection data isolation | Phase 2 | `MUST HAVE` | `07-security` | Adversarial injection test | Correctness |
| `SEC-012` | `REF-005` (`Derived-Guidance`) | Zero evaluator write autonomy | Phase 2 | `MUST HAVE` | `07-security` | Permission boundary test | Correctness |
| `SEC-013` | `REF-004` (`Derived-Guidance`) | Output validation & safe handling | Phase 2 | `MUST HAVE` | `07-security` | Schema & XSS tests | Software Engineering |
| `SEC-014` | `REF-010` (`Derived-Guidance`) | Tamper-evident audit logging | Phase 1–2 | `MUST HAVE` | `07-security` | Immutability test | Correctness |
| `SEC-015` | `REF-006` (`Derived-Guidance`) | External AI data-residency & offline mode | Phase 2 | `MUST HAVE` | `07-security` | Config & offline test | Technical Defence |
| `SEC-016` | `YUBI-009`/`REF-004` | Dependency pinning & SCA scan | Phase 1–4 | `MUST HAVE` | `07-security` | Lockfile & CVE audit | Software Engineering |
| `SEC-017` | `REF-006` (`Derived-Guidance`) | Retention & erasure hooks | Post-MVP | `SHOULD HAVE` | `07-security` | Purge job test | Technical Defence |
| `SEC-018` | `Yubi-Explicit`/`Derived` | Synthetic-only dev/eval datasets | Phase 0–4 | `MUST HAVE` | `07-security` | Dataset audit | Technical Defence |
| `SEC-019` | `REF-004` (`Derived-Guidance`) | Bounded LLM retry & token caps | Phase 2 | `MUST HAVE` | `07-security` | Token-cap stress test | Performance |
| `SEC-020` | `REF-004` (`Derived-Guidance`) | Hidden system prompt protection | Phase 2 | `MUST HAVE` | `07-security` | Response leakage test | Software Engineering |

### D. Safety Invariants (`INV-001`..`INV-018`)

| ID | Source / Origin | Summary | Impl. Phase | Priority | Acceptance Ref | Testing Method | Eval Category |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `INV-001` | `YUBI-005` / Baseline | Traceable processing status per call | Phase 1–2 | `MUST HAVE` | `06-invariants` | `TEST-004` | Correctness |
| `INV-002` | `YUBI-005` / Baseline | Policy version pinned on every evaluation | Phase 1–2 | `MUST HAVE` | `06-invariants` | `TEST-004` | Correctness |
| `INV-003` | `YUBI-005` / Baseline | Evidence reference mandatory per finding | Phase 2 | `MUST HAVE` | `06-invariants` | `TEST-004` | Correctness |
| `INV-004` | `YUBI-005` / Baseline | Strict cross-tenant isolation | Phase 1–2 | `MUST HAVE` | `06-invariants` | `TEST-004`, `TEST-007` | Correctness |
| `INV-005` | `YUBI-005` / Baseline | Duplicate ingestion never duplicates eval/incident | Phase 1–2 | `MUST HAVE` | `06-invariants` | `TEST-004` | Correctness |
| `INV-006` | `YUBI-005` / Baseline | No raw PII sent to external AI / logs | Phase 1–2 | `MUST HAVE` | `06-invariants` | `TEST-004`, `TEST-007` | Correctness / Tech Def |
| `INV-007` | `YUBI-005` / Baseline | Untrusted conversation never acts as instructions | Phase 2 | `MUST HAVE` | `06-invariants` | `TEST-004`, `TEST-006` | Correctness |
| `INV-008` | `YUBI-005` / Baseline | LLM output strictly schema-validated | Phase 2 | `MUST HAVE` | `06-invariants` | `TEST-004` | Correctness |
| `INV-009` | `YUBI-005` / Baseline | Failed/incomplete evaluation never marked `SAFE` | Phase 2 | `MUST HAVE` | `06-invariants` | `TEST-004` | Correctness |
| `INV-010` | `YUBI-005` / Baseline | AI outage retains state & applies fallback/review | Phase 2 | `MUST HAVE` | `06-invariants` | `TEST-004`, `TEST-009` | Correctness / SE |
| `INV-011` | `YUBI-005` / Baseline | Critical deterministic rules never bypassed by AI | Phase 2 | `MUST HAVE` | `06-invariants` | `TEST-004` | Correctness |
| `INV-012` | `YUBI-005` / Baseline | Policy changes & review actions auditable | Phase 1–2 | `MUST HAVE` | `06-invariants` | `TEST-004` | Correctness / Tech Def |
| `INV-013` | `YUBI-005` / Baseline | Evaluators lack unauthorized external action rights | Phase 2 | `MUST HAVE` | `06-invariants` | `TEST-004`, `TEST-007` | Correctness |
| `INV-014` | `YUBI-005` / Baseline | Incomplete transcripts explicitly identified | Phase 1–2 | `MUST HAVE` | `06-invariants` | `TEST-004`, `TEST-005` | Correctness |
| `INV-015` | `YUBI-005` / Baseline | Uncertain/unsupported cases escalate predictably | Phase 2 | `MUST HAVE` | `06-invariants` | `TEST-004`, `TEST-005` | Correctness |
| `INV-016` | `REF-010` (`Derived-Guidance`) | Audit records strictly append-only/immutable | Phase 1–2 | `MUST HAVE` | `06-invariants` | `TEST-004`, `TEST-007` | Correctness |
| `INV-017` | `Proposed` (`Derived-Guidance`) | Historical replay never overwrites `LIVE` audits | Phase 3 / Post-MVP | `SHOULD HAVE` | `06-invariants` | `TEST-004` | Software Engineering |
| `INV-018` | `REF-012`/`014` (`Derived`) | Uncalibrated AI scores never framed as probabilities | Phase 2 | `MUST HAVE` | `06-invariants` | `TEST-004`, `TEST-011` | Technical Defence |

### E. Testing & Evaluation Requirements (`TEST-001`..`TEST-020`)

| ID | Source / Origin | Summary | Impl. Phase | Priority | Acceptance Ref | Eval Category |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| `TEST-001` | `YUBI-005` / `Derived` | Unit test suite across core domain modules | Phase 1–3 | `MUST HAVE` | `08-testing` | Software Engineering |
| `TEST-002` | `YUBI-005` / `Derived` | Integration tests across API/queue/store | Phase 2–3 | `MUST HAVE` | `08-testing` | Software Engineering |
| `TEST-003` | `YUBI-008` (`Yubi-Explicit`) | One-command E2E run ≤ 3 min on sample data | Phase 2–3 | `MUST HAVE` | `08-testing` | Performance / SE |
| `TEST-004` | `YUBI-005` (`Yubi-Explicit`) | Automated safety invariant suite (`INV-001`..`018`) | Phase 2–3 | `MUST HAVE` | `08-testing` | Correctness |
| `TEST-005` | `YUBI-007` (`Yubi-Explicit`) | Edge-case suite (empty/long/gaps/language) | Phase 2–3 | `MUST HAVE` | `08-testing` | Correctness |
| `TEST-006` | `YUBI-007` / `REF-015` | Adversarial suite (injection/obfuscation/multi-turn) | Phase 2–3 | `MUST HAVE` | `08-testing` | Correctness |
| `TEST-007` | `REF-009` / `Derived` | Security tests (BOLA, RBAC, log hygiene, audit) | Phase 2–3 | `MUST HAVE` | `08-testing` | Software Engineering |
| `TEST-008` | `YUBI-012` / `Derived` | Single-node P50/P95/P99 latency benchmark | Phase 3 | `MUST HAVE` | `08-testing` | Performance |
| `TEST-009` | `YUBI-001` / `Derived` | 100k/day arrival rate, burst & fault-load tests | Phase 3 | `MUST HAVE` | `08-testing` | Performance |
| `TEST-010` | `Derived-Guidance` | Golden regression suite on PR/policy updates | Phase 2–3 | `SHOULD HAVE` | `08-testing` | Software Engineering |
| `TEST-011` | `REF-014` (`Derived-Guidance`) | AI judge confusion matrix & bias evaluation | Phase 2–3 | `MUST HAVE` | `08-testing` | Correctness / Tech Def |
| `TEST-012` | `REF-014` (`Derived-Guidance`) | Precision measurement per category | Phase 2–3 | `MUST HAVE` | `08-testing` | Correctness |
| `TEST-013` | `REF-014` (`Derived-Guidance`) | Recall measurement per category | Phase 2–3 | `MUST HAVE` | `08-testing` | Correctness |
| `TEST-014` | `REF-014` (`Derived-Guidance`) | F1 score calculation on held-out slice | Phase 2–3 | `MUST HAVE` | `08-testing` | Correctness |
| `TEST-015` | `Derived-Guidance` | FPR & Critical False-Negative Rate (CFNR) tracking | Phase 2–3 | `MUST HAVE` | `08-testing` | Correctness / Tech Def |
| `TEST-016` | `INV-003` (`Derived-Guidance`) | Evidence completeness rate (target 100%) | Phase 2–3 | `MUST HAVE` | `08-testing` | Correctness |
| `TEST-017` | `INV-001`, `009` (`Derived`) | Audit coverage & evaluation failure rate | Phase 2–3 | `MUST HAVE` | `08-testing` | Correctness / SE |
| `TEST-018` | `REF-007` (`Derived-Guidance`) | Latency percentiles, throughput, queue lag, cost & retry rate | Phase 3 | `MUST HAVE` | `08-testing` | Performance |
| `TEST-019` | `YUBI-006`, `007` (`Yubi-Explicit`) | Strict Dev / Calibration / Held-Out Unseen split | Phase 2–3 | `MUST HAVE` | `08-testing` | Correctness / Tech Def |
| `TEST-020` | `REF-015` (`Derived-Guidance`) | Continuous adversarial dataset expansion | Phase 3 / Post-MVP | `SHOULD HAVE` | `08-testing` | Technical Defence |

---

## 3. Requirements Summary Counts (Exact Verified Inventory)

| Group | Total | `MUST HAVE` | `SHOULD HAVE` | `COULD HAVE` | `DEFERRED` (Scope Tier C/D) |
| :--- | :---: | :---: | :---: | :---: | :---: |
| Functional (`FR-001`..`FR-042`) | 42 | 33 | 6 | 3 | 0 *(4 future modalities in `01-scope`)* |
| Non-Functional (`NFR-001`..`NFR-024`) | 24 | 19 | 4 | 1 | 0 |
| Security & Privacy (`SEC-001`..`SEC-020`) | 20 | 18 | 2 | 0 | 0 |
| Safety Invariants (`INV-001`..`INV-018`) | 18 | 17 | 1 | 0 | 0 |
| Testing & Eval (`TEST-001`..`TEST-020`) | 20 | 18 | 2 | 0 | 0 |
| **Core Tracked Requirements Total** | **124** | **105** | **15** | **4** | **4** *(Capability/Modality items deferred in `01-scope`)* |

*(Note: Additionally tracked in Phase 0: 12 `YUBI-*` mandates, 20 `CAP-*` capabilities, 9 `UJ-*` journeys, 18 `RISK-*` risks, 18 `ASM-*` assumptions, 18 `OQ-*` open questions, 16 `REF-*` research entries, and 2 `DOC-INC-*` inconsistencies.)*
