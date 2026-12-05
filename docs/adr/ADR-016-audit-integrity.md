# ADR-016: Audit Event Integrity Strategy

- **1. Decision ID:** `ADR-016`
- **2. Title:** Application & DB-Role Append-Only `audit_events` with Reserved Hash-Chain Hook
- **3. Status:** Accepted (Phase 1)
- **4. Context:** `INV-012`, `INV-016`, `SEC-014`, and NIST `AU-2`/`AU-3`/`AU-9` (`REF-010a`) require immutable audit logs for ingestion, policy changes, evaluations, and human reviews, while keeping MVP scope realistic.
- **5. Problem:** Prevent accidental or unauthorized modification/deletion of audit records without over-building a blockchain/WORM ledger in MVP.
- **6. Options Considered:** (A) Strict append-only `audit_events` table (`REVOKE UPDATE, DELETE` for app DB role + service-layer immutability) with nullable `prev_event_hash` / `event_hash` columns reserved for Tier B cryptographic hash-chaining/WORM checkpoints; (B) Mutable standard log table; (C) External immutable ledger DB (QLDB/blockchain) in MVP.
- **7. Advantages:** Zero extra infrastructure, genuine DB-enforced protection against app-level tampering/bugs (`UPDATE`/`DELETE` raises permission error), and seamless Tier B upgrade path to SHA-256 hash-chaining.
- **8. Disadvantages:** Does not alone protect against a compromised PostgreSQL superuser (`DBA`) until Tier B external WORM checkpointing is enabled (explicitly documented per `INV-016`).
- **9. Selected Approach:** **Option A — App + DB-Role Append-Only Enforcement + Reserved Hash-Chain Hook.**
- **10. Reasons:** Meets `INV-016` honestly without fabricating cryptographic tamper-evidence guarantees in MVP.
- **11. Security Implications:** App DB user has `INSERT, SELECT` only on `audit_events` (migrations run under separate admin role); audit payloads are PII-scrubbed (`SEC-010`).
- **12. Performance Implications:** Single `INSERT` append per lifecycle event scales smoothly with time-partitioning readiness.
- **13. Alternatives Rejected:** Option B (violates `INV-016`); Option C (unjustified operational bloat for MVP).
- **14. Future Reconsideration Conditions:** Enable background per-tenant SHA-256 hash-chain signer + external WORM object-storage snapshots in Tier B.
