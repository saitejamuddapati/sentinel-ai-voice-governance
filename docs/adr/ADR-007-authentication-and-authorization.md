# ADR-007: Authentication and Authorization

- **1. Decision ID:** `ADR-007`
- **2. Title:** Dual-Mode Auth (JWT for Users + Hashed Scoped API Keys for Integrations) with RBAC + Object Ownership
- **3. Status:** Accepted (Phase 1)
- **4. Context:** SENTINEL serves both interactive human users (Safety Reviewers, Compliance Admins, Auditors) and headless upstream voice-agent ingestion pipelines (`IntegrationDev` / service principals) across multiple tenants (`INV-004`, `SEC-001`–`SEC-003`).
- **5. Problem:** Support human login sessions and machine-to-machine ingestion tokens securely with strict tenant isolation and BOLA defense.
- **6. Options Considered:** (A) Signed JWT (`HS256`/`RS256`) for human UI sessions + SHA-256/HMAC-hashed prefix-indexed API keys (`api_credentials`) for ingestion integrations, backed by RBAC + tenant/object ownership guards; (B) Static shared secret header; (C) Full external OIDC-only IdP requirement.
- **7. Advantages:** Option A works out-of-the-box offline in Docker Compose (no external IdP required for the 3-min demo `YUBI-008`), cleanly separates machine ingestion credentials (revocable per `VoiceAgent`/integration) from human reviewer sessions, and never stores raw API keys in DB (`key_hash` only).
- **8. Disadvantages:** Requires key rotation endpoints and password/hash management (`argon2`/`bcrypt`) for local dev/demo accounts.
- **9. Selected Approach:** **Option A — Signed JWT + Hashed Scoped API Keys + RBAC + BOLA Ownership Enforcement.**
- **10. Reasons:** Satisfies `SEC-001`–`SEC-003` and OWASP `API1:2023` (BOLA) while remaining self-contained for automated testing and extensible to enterprise OIDC/JWKS later.
- **11. Security Implications:** `tenant_id` is extracted **strictly from verified token/API-key claims**, never trusted from request bodies; API keys carry narrow scopes (e.g., `calls:ingest` only, preventing policy tampering if an ingestion key leaks).
- **12. Performance Implications:** Prefix-indexed API-key lookup + in-memory short TTL verification cache adds <1ms overhead per request.
- **13. Alternatives Rejected:** Option B (violates `SEC-001`–`SEC-003` and cannot isolate tenants/roles); Option C (breaks offline single-command evaluation).
- **14. Future Reconsideration Conditions:** Plug external enterprise OIDC/SSO (JWKS verification) into the `AuthProviderPort` for production deployment.
