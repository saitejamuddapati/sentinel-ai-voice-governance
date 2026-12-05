# Architecture Decision Records (ADRs) — SENTINEL

**Purpose:** Index of all 18 Phase 1 architectural decisions (`ADR-001`–`ADR-018`) governing SENTINEL (`sentinel-ai-voice-governance`). Every ADR uses verified stable technology baselines (as of December 2026; zero prerelease critical components) and documents security, performance, trade-offs, rejected options, and future reconsideration triggers.

## Selected Technology Stack Summary

| Layer | Selected Technology (Stable Baseline) | License | ADR |
| :--- | :--- | :--- | :--- |
| **Architecture Style** | Modular Monolith + Separate Worker Process (`JobQueuePort` abstraction) | N/A | [ADR-001](./ADR-001-overall-architecture.md) |
| **Backend Runtime & API** | Python `3.12.x` + FastAPI `0.165.x` + Pydantic `2.14.x` + Uvicorn | MIT / PSF | [ADR-002](./ADR-002-backend-framework.md) |
| **Frontend Console** | React `19.x` + TypeScript + Vite `8.x` SPA (`Node.js 24 LTS`) | MIT | [ADR-003](./ADR-003-frontend-framework.md) |
| **Primary Database** | PostgreSQL `17.x` (durable source of truth) | PostgreSQL | [ADR-004](./ADR-004-database.md) |
| **Background Processing** | PostgreSQL `SELECT ... FOR UPDATE SKIP LOCKED` + Transactional `outbox_events` behind `JobQueuePort` | PostgreSQL / MIT | [ADR-005](./ADR-005-background-processing.md) |
| **Data Access & Migrations** | SQLAlchemy `2.0.x` (async/sync) + `psycopg` `3.3.x` + Alembic | MIT / LGPL | [ADR-006](./ADR-006-data-access-and-migrations.md) |
| **Auth & RBAC** | Signed JWT (HS256/RS256) for UI/users + SHA-256 hashed scoped API keys for integrations | Standard | [ADR-007](./ADR-007-authentication-and-authorization.md) |
| **AI Provider Layer** | `AIProviderPort` supporting HTTP LLM APIs, local OpenAI-compatible runtime, & deterministic/offline fallback | Internal Port | [ADR-008](./ADR-008-ai-provider-abstraction.md) |
| **Contextual Evaluation** | Read-only redacted prompt framing + strict JSON Schema gate + `EvidenceVerifier` | Internal | [ADR-009](./ADR-009-contextual-evaluation.md) |
| **Policy DSL** | Declarative JSON/YAML validated by JSON Schema Draft 2020-12 (no `eval`/arbitrary code) | Standard | [ADR-010](./ADR-010-policy-dsl.md) |
| **Observability** | OpenTelemetry SDK `1.45.x` + `structlog` `26.1.x` (PII-scrubbed) + Prometheus/OTLP metrics | Apache-2.0 / MIT | [ADR-011](./ADR-011-observability.md) |
| **Containerization** | Multi-stage Docker + Docker Compose (`api`, `worker`, `postgres`, `frontend`) | Apache-2.0 | [ADR-012](./ADR-012-containerization.md) |
| **Dependency Locking** | `uv` (`uv.lock`) for Python + `npm`/`pnpm` lockfile (`package-lock.json`) for Node | Apache-2.0 / MIT | [ADR-013](./ADR-013-dependency-management.md) |
| **Multi-Tenant Isolation** | Shared-schema logical isolation with mandatory auth-derived `tenant_id` scoping + PostgreSQL RLS option | PostgreSQL | [ADR-014](./ADR-014-multi-tenant-isolation.md) |
| **Data Protection & PII** | Layered regex/checksum + optional Presidio `2.2.366` / spaCy `3.8.x` behind `PiiDetectorPort` | MIT | [ADR-015](./ADR-015-data-protection.md) |
| **Audit Integrity** | App/DB-enforced append-only `audit_events` + reserved `prev_event_hash` hook for Tier B WORM/hash-chain | PostgreSQL | [ADR-016](./ADR-016-audit-integrity.md) |
| **Benchmarking & Testing** | Pytest `9.2.x` + HTTPX `0.29.x` + Schemathesis + Playwright `1.65.x` + 7-metric bounded runner | MIT / Apache-2.0 | [ADR-017](./ADR-017-performance-benchmarking.md) |
| **Frontend State & API** | OpenAPI-typed client + TanStack Query + explicit uncertainty/coverage badges | MIT | [ADR-018](./ADR-018-frontend-integration.md) |
