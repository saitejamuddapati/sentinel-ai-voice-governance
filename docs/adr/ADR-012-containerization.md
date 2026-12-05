# ADR-012: Containerization and Local Deployment

- **1. Decision ID:** `ADR-012`
- **2. Title:** Multi-Stage Dockerfiles + Docker Compose with Single-Command E2E Runner
- **3. Status:** Accepted (Phase 1; Updated Phase 1.1)
- **4. Context:** `YUBI-004` requires a `Dockerfile`/pinned build configuration, and `YUBI-008` mandates **one documented command** that builds and runs SENTINEL end-to-end on sample evaluation data within **3 minutes (180 seconds)**.
- **5. Problem:** Guarantee fast, reproducible multi-component startup (`api`, `worker`, `postgres`, `frontend`) within the 180s wall-clock ceiling.
- **6. Options Considered:** (A) Multi-stage `Dockerfile` (`Python 3.12+` slim + `uv --frozen` sync; `Node.js Active LTS` Vite builder + `Nginx stable`; `PostgreSQL 17`; exact tags/digests pinned in Phase 2) + `docker-compose.yml` + single `./scripts/run-e2e.sh` (or `make eval`) entrypoint; (B) Kubernetes/Helm as sole dev entrypoint; (C) Bare-metal manual pip/npm setup.
- **7. Advantages:** Option A guarantees identical environments across evaluator machines, builds fast with `uv` wheel caching, avoids downloading multi-hundred-MB spaCy transformer models during the 3-min demo (using fast deterministic + regex/checksum PII core by default), and runs cleanly offline.
- **8. Disadvantages:** Docker daemon must be available (fallback native `uv` local runner script also documented for non-Docker environments if needed).
- **9. Selected Approach:** **Option A — Multi-Stage Docker + Docker Compose + One-Command Runner.**
- **10. Reasons:** Directly satisfies `YUBI-004`, `YUBI-008`, and `YUBI-009` with predictable sub-180s execution.
- **11. Security Implications:** Non-root container users, `.dockerignore` excluding `.env`/secrets/notes, pinned base image digests/tags.
- **12. Performance Implications:** Multi-stage builds keep images small; `healthcheck` readiness probes prevent race conditions between Postgres migrations and API/Worker startup.
- **13. Alternatives Rejected:** Option B (minikube/kind setup exceeds 3-min budget); Option C (host Python/OS drift risks).
- **14. Future Reconsideration Conditions:** Add Kubernetes Helm/Kustomize manifests in production deployment without altering container images.
