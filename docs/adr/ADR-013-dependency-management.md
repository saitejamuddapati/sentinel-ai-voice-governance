# ADR-013: Dependency and Version Management

- **1. Decision ID:** `ADR-013`
- **2. Title:** `uv` (`uv.lock`) for Python + `npm` (`package-lock.json`) for Node + Pinned SCA Thresholds
- **3. Status:** Accepted (Phase 1)
- **4. Context:** `YUBI-009` (`SEC-016a`) mandates pinned dependencies, while `SEC-016b` enforces 0 unmitigated patched `HIGH`/`CRITICAL` CVEs (`LLM04:2026`).
- **5. Problem:** Ensure deterministic transitive dependency resolution and fast Docker builds within 3 minutes (`YUBI-008`).
- **6. Options Considered:** (A) `uv` (`pyproject.toml` + `uv.lock` with `--frozen`) for Python + `npm ci` (`package-lock.json`) for Node; (B) `pip` + `requirements.txt` without hashes/lockfile; (C) Poetry.
- **7. Advantages:** `uv` resolves and installs locked wheels 10–100× faster than `pip`/Poetry (crucial for ≤180s build+run), locks exact transitive hashes in `uv.lock`, and integrates with `pip-audit`/OSV vulnerability checks (`SEC-016b`).
- **8. Disadvantages:** Requires `uv` installed in builder Docker stage (official binary layer is trivial).
- **9. Selected Approach:** **Option A — `uv` (`uv.lock`) + `npm` (`package-lock.json`).**
- **10. Reasons:** Fastest reproducible builds matching `YUBI-008`, `YUBI-009`, and `SEC-016a`/`SEC-016b`.
- **11. Security Implications:** Exact hash-pinned lockfiles mitigate dependency-confusion and silent upstream supply-chain drift (`LLM04:2026`).
- **12. Performance Implications:**Dramatically cuts container build time in `TEST-003`.
- **13. Alternatives Rejected:** Option B (`requirements.txt` drifts transitively); Option C (Poetry install slower in cold Docker builds).
- **14. Future Reconsideration Conditions:** None foreseen; `pyproject.toml` follows PEP 621 standard if tooling changes.
