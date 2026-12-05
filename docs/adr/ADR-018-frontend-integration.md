# ADR-018: Frontend State and API Integration

- **1. Decision ID:** `ADR-018`
- **2. Title:** OpenAPI-Generated TypeScript Client + TanStack Query + Explicit Uncertainty UI State
- **3. Status:** Accepted (Phase 1; Updated Phase 1.1)
- **4. Context:** `Workstream K` requires 13 frontend screens (`Human Review Workspace`, `Evaluation Details`, `Policy Management`, etc.) that never hide uncertainty, incomplete coverage, unverified action provenance, or uncalibrated confidence (`NFR-018`, `NFR-019`).
- **5. Problem:** Keep frontend types synchronized with FastAPI OpenAPI 3.1 contracts while managing server state cleanly.
- **6. Options Considered:** (A) OpenAPI-generated TypeScript types (`openapi-typescript`) from `docs/contracts/openapi.yaml` + TanStack Query (cursor-paginated queries via `{items, next_cursor, has_more}`, `tenant_slug` login, canonical `/api/v1/policy-versions/{policy_version_id}/lifecycle`) + lightweight React Context/Zustand for auth/filter UI state; (B) Redux Toolkit with hand-written interfaces.
- **7. Advantages:** Zero schema drift between `docs/contracts/openapi.yaml` and React components, automatic caching/loading/error/retry states per screen, and minimal boilerplate.
- **8. Disadvantages:** Requires regenerating client types when OpenAPI schema changes.
- **9. Selected Approach:** **Option A — OpenAPI TypeScript Types + TanStack Query + Minimal Local UI State.**
- **10. Reasons:** Enforces end-to-end type safety across all 4 orthogonal status enums (`processing_status`, `assessment_verdict`, `coverage_status`, `incident_status`) so UI never misrenders degraded/uncertain states.
- **11. Security Implications:** Bearer tokens stored in memory/httpOnly-cookie session pattern (never raw `localStorage` if cookie/BFF used, or short-lived memory token in MVP SPA); strict JSX escaping (`SEC-013`).
- **12. Performance Implications:** Cursor-based pagination (`cursor`, `limit`, `has_more`) and TanStack Query stale-while-revalidate caching keep large incident queues responsive.
- **13. Alternatives Rejected:** Option B (hand-written DTOs drift from backend OpenAPI contracts).
- **14. Future Reconsideration Conditions:** Add WebSocket/SSE live-poll push updates if real-time mid-call streaming (Tier C) is later authorized.
