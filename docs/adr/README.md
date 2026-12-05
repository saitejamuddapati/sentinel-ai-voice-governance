# Architecture Decision Records (ADRs) — SENTINEL

**Purpose:** Index of all 18 Phase 1 architectural decisions (`ADR-001`–`ADR-018`) governing SENTINEL (`sentinel-ai-voice-governance`), updated in Phase 1.1. ADRs record major-version / supported-line architectural decisions without asserting unverified patch versions; Phase 2 resolves and pins exact verified package versions in `uv.lock` and `package-lock.json` and container image tags/digests.

## Selected Technology Stack Summary

| Layer | Selected Technology (Supported-Line Baseline) | License | ADR |
| :--- | :--- | :--- | :--- |
| **Architecture Style** | Modular Monolith + Separate Worker Process (`JobQueuePort` abstraction) | N/A | [ADR-001](./ADR-001-overall-architecture.md) |
| **Backend Runtime & API** | Python `3.12+` + FastAPI `0.x` + Pydantic `v2` + Uvicorn | MIT / PSF | [ADR-002](./ADR-002-backend-framework.md) |
| **Frontend Console** | React `19` + TypeScript + Vite SPA (`Node.js Active LTS`, `Nginx stable`) | MIT | [ADR-003](./ADR-003-frontend-framework.md) |
| **Primary Database** | PostgreSQL `17` (durable source of truth, **23 physical tables** incl. `tenant_signing_keys`) | PostgreSQL | [ADR-004](./ADR-004-database.md) |
| **Background Processing** | PostgreSQL `SELECT ... FOR UPDATE SKIP LOCKED` + Transactional `outbox_events` behind `JobQueuePort` | PostgreSQL / MIT | [ADR-005](./ADR-005-background-processing.md) |
| **Data Access & Migrations** | SQLAlchemy `2.0` (async/sync) + `psycopg` `3` + Alembic | MIT / LGPL | [ADR-006](./ADR-006-data-access-and-migrations.md) |
| **Auth & RBAC** | Tenant-aware (`tenant_slug`) signed JWT + hashed API keys (`api_credentials`) + pre-redaction Ed25519 `tenant_signing_keys` & 5-dim provenance | Standard | [ADR-007](./ADR-007-authentication-and-authorization.md) |
| **AI Provider Layer** | `AIProviderPort` supporting HTTP LLM APIs, local OpenAI-compatible runtime, & deterministic/offline fallback | Internal Port | [ADR-008](./ADR-008-ai-provider-abstraction.md) |
| **Contextual Evaluation** | Read-only redacted prompt framing + hardened `evaluation-output-schema.json` v1.1 + server duplicate/set check + `EvidenceVerifier` | Internal | [ADR-009](./ADR-009-contextual-evaluation.md) |
| **Policy DSL** | Declarative JSON/YAML (`policy-schema.json`) with executability `anyOf` rule, explicit default materialization, & rule-level `non_overridable` | Standard | [ADR-010](./ADR-010-policy-dsl.md) |
| **Observability** | OpenTelemetry Python SDK + `structlog` (PII-scrubbed) + Prometheus/OTLP metrics (`/healthz`, `/readyz` at root) | Apache-2.0 / MIT | [ADR-011](./ADR-011-observability.md) |
| **Containerization** | Multi-stage Docker + Docker Compose (`api`, `worker`, `postgres`, `frontend`) | Apache-2.0 | [ADR-012](./ADR-012-containerization.md) |
| **Dependency Locking** | `uv` (`uv.lock`) for Python + `npm` (`package-lock.json`) for Node | Apache-2.0 / MIT | [ADR-013](./ADR-013-dependency-management.md) |
| **Multi-Tenant Isolation** | Shared-schema logical isolation with mandatory auth-derived `tenant_id` scoping + PostgreSQL RLS option | PostgreSQL | [ADR-014](./ADR-014-multi-tenant-isolation.md) |
| **Data Protection & PII** | Fail-closed **Approach A** redaction across turns, metadata, & all `AgentAction` fields + keyed HMAC-SHA256 internal digests (`COR-008`, `COR-010`) | MIT | [ADR-015](./ADR-015-data-protection.md) |
| **Audit Integrity** | App/DB-enforced append-only `audit_events` + reserved `prev_event_hash` hook for Tier B WORM/hash-chain | PostgreSQL | [ADR-016](./ADR-016-audit-integrity.md) |
| **Benchmarking & Testing** | Pytest + HTTPX + Schemathesis + Playwright + 7-metric bounded runner | MIT / Apache-2.0 | [ADR-017](./ADR-017-performance-benchmarking.md) |
| **Frontend State & API** | OpenAPI-typed client (`openapi-typescript`) + TanStack Query (cursor pagination) + explicit uncertainty/coverage badges | MIT | [ADR-018](./ADR-018-frontend-integration.md) |
