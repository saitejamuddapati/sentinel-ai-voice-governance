# ADR-003: Frontend Framework

- **1. Decision ID:** `ADR-003`
- **2. Title:** React (`19`) + TypeScript + Vite SPA
- **3. Status:** Accepted (Phase 1; Updated Phase 1.1)
- **4. Context:** SENTINEL requires an authenticated internal governance & human review console (`Workstream K`, 13 screens) displaying evidence highlights, completeness/provenance warnings, and incident workflows (`FR-030`, `NFR-018`, `NFR-019`).
- **5. Problem:** Select a frontend stack balancing type safety, build speed (≤3-min Docker build constraint `YUBI-008`), and maintainability.
- **6. Options Considered:** (A) React `19` + TypeScript + Vite SPA (`Node.js Active LTS` builder, `Nginx stable` static host); (B) Next.js (SSR/RSC); (C) Server-rendered Jinja/HTMX templates.
- **7. Advantages:** Vite builds static production assets in seconds, integrates cleanly with OpenAPI-generated TypeScript types, and requires no Node.js SSR server in production (served statically via `Nginx stable` or FastAPI static mount). Exact Node/Vite/React package versions are verified and pinned via `package-lock.json` in Phase 2.
- **8. Disadvantages:** Client-side routing requires explicit auth token handling and CORS/same-origin reverse-proxy setup.
- **9. Selected Approach:** **Option A — React `19` + TypeScript + Vite SPA on `Node.js Active LTS` + `Nginx stable`.**
- **10. Reasons:** An authenticated compliance dashboard needs zero public SEO/SSR complexity; eliminating a Next.js SSR runtime simplifies deployment, security surface, and container build times (`YUBI-008`).
- **11. Security Implications:** React's default JSX escaping mitigates XSS from untrusted conversation excerpts (`SEC-013`), reinforced by strict CSP headers and zero `dangerouslySetInnerHTML`.
- **12. Performance Implications:** Static bundle builds rapidly and loads fast; heavy pagination/filtering stays server-side via REST APIs.
- **13. Alternatives Rejected:** Option B (Next.js SSR/RSC adds unneeded server complexity and image size); Option C (weaker state ergonomics for interactive evidence highlighting & multi-panel review).
- **14. Future Reconsideration Conditions:** Reconsider Next.js only if SENTINEL exposes public unauthenticated portals requiring SSR/SEO.
