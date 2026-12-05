# ADR-014: Multi-Tenant Isolation Strategy

- **1. Decision ID:** `ADR-014`
- **2. Title:** Shared-Schema Tenant Isolation with Auth-Derived Scoping & PostgreSQL RLS Defense-in-Depth
- **3. Status:** Accepted (Phase 1)
- **4. Context:** `INV-004` and `SEC-003` (`API1:2023` BOLA) strictly prohibit exposing one tenant's calls, findings, policies, or incidents to another tenant.
- **5. Problem:** Choose a multi-tenancy data architecture balancing strong isolation, operational simplicity, and 100k/day scale.
- **6. Options Considered:** (A) Shared schema with mandatory `tenant_id` NOT NULL on all tenant-owned tables, composite `(tenant_id, id)` foreign keys/indexes, auth-derived `TenantContext` repository enforcement, + optional PostgreSQL Row-Level Security (RLS); (B) Schema-per-tenant; (C) Database-per-tenant.
- **7. Advantages:** Option A supports zero-friction tenant onboarding, single Alembic migration stream, high connection-pool efficiency, and dual enforcement (application repository layer + PostgreSQL RLS).
- **8. Disadvantages:** Requires strict discipline ensuring no raw query bypasses `TenantScopedRepository` (enforced via automated BOLA suite `TEST-007`).
- **9. Selected Approach:** **Option A — Shared Schema + Auth-Derived Repository Scoping + Optional PostgreSQL RLS.**
- **10. Reasons:** Prevents BOLA cleanly while keeping single-database simplicity for the MVP and 100k/day target.
- **11. Security Implications:** Every API lookup checks `WHERE tenant_id = :auth_tenant_id AND id = :resource_id` returning `404`/`403` on mismatch; `tenant_id` in request bodies is ignored or rejected if conflicting with auth token.
- **12. Performance Implications:** Leading `tenant_id` in composite B-tree indexes `(tenant_id, created_at)`, `(tenant_id, idempotency_key)` keeps queries fast across tenants.
- **13. Alternatives Rejected:** Options B & C (migration and connection-pool explosion as tenant count grows).
- **14. Future Reconsideration Conditions:** Dedicated single-tenant PostgreSQL clusters only if enterprise contractual residency mandates physical separation.
