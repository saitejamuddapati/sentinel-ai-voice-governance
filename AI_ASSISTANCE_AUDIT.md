# AI Assistance Transparency & Audit Log

**Candidate:** Muddapati Sai Teja (`23BCE9766`, VIT-AP)  
**Project:** SENTINEL (`sentinel-ai-voice-governance`) — Problem Statement 4

## 1. AI Utilities Utilized During Construction
- **Antigravity Agentic AI Engineering Assistant (Google DeepMind / Gemini):** Used for structured requirements engineering (`docs/discovery/`), architecture & OpenAPI 3.1 contract authoring (`docs/contracts/`), Python backend modular monolith implementation (`src/sentinel/`), React 19 frontend scaffolding (`frontend/`), and automated test/benchmark harness generation under human direction.

## 2. Documented AI Flaws Diagnosed and Fixed
1. **Unreproducible Signing Envelope in Early Phase 1 Spec:** The initial AI-generated Ed25519 design embedded server-assigned internal DB UUIDs (`tenant_id`, `voice_agent_id`) inside the canonical payload that upstream voice agents sign. During independent architectural review (Phase 2 Preflight), this was diagnosed as mathematically unreproducible by external clients and refactored to upstream-provisioned identifiers (`tenant_slug`, `external_agent_key`, `external_call_id`, `event_nonce`, UTC `Z` `execution_timestamp`).
2. **Draft 2020-12 `semantic_criteria: null` Validation Crash (`policy_management/service.py`):** Initial policy lifecycle validation passed `semantic_criteria: None` into `Draft202012Validator(policy-schema.json)`, causing `ValidationError: None is not of type 'object'` when validating deterministic-only starter policies during `bootstrap-demo`. Diagnosed via live PostgreSQL CLI run and fixed by stripping null `semantic_criteria` prior to JSON Schema validation while enforcing `anyOf` non-empty executability.
3. **Cross-Tenant Signature Rejection Diagnostic (`test_accuracy_metrics.py`):** Held-out synthetic records initially signed for `yubi-demo` scored `85.7%` precision inside an isolated random-slug test tenant because SENTINEL's JCS envelope correctly rejected mismatched `tenant_slug` signatures (`INVALID_SIGNATURE`); re-signing per target test tenant resolved precision/recall to `1.0000`.
4. **Windows 64-bit Handle Overflow in `_get_peak_rss_mb()`:** Initial `ctypes.windll.kernel32.GetCurrentProcess()` lacked `restype = wintypes.HANDLE`, causing `0xc0000008` in peak RSS telemetry until explicit 64-bit `HANDLE` ctypes prototypes were added.
