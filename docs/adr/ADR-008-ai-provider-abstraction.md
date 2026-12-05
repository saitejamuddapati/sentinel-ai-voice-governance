# ADR-008: AI Provider Abstraction

- **1. Decision ID:** `ADR-008`
- **2. Title:** Provider-Agnostic `AIProviderPort` with External, Local, and Offline Fallback Modes
- **3. Status:** Accepted (Phase 1)
- **4. Context:** Whether Yubi's evaluation environment allows external LLM API calls or requires offline execution is unconfirmed (`OQ-009`, `OQ-010`), and external providers experience timeouts and `429` rate limits (`INV-010`).
- **5. Problem:** Decouple Track 2 contextual evaluation from any single AI vendor while ensuring the 3-minute E2E evaluation runs reliably offline or online.
- **6. Options Considered:** (A) `AIProviderPort` protocol with 3 concrete adapters (`OpenAICompatibleAdapter` / `GeminiAdapter`, `LocalHttpAdapter` e.g. Ollama/vLLM, and `OfflineDeterministicFallbackAdapter` / `MockCalibratedAdapter`); (B) Direct hardcoded OpenAI/Gemini SDK calls inside evaluation service.
- **7. Advantages:** Option A guarantees vendor portability (`FR-040`), zero internet/API-key dependency for offline CI and `TEST-003`, clean fault-injection testing (`INV-010`), and unified `ModelRun` token/latency tracking (`NFR-017`).
- **8. Disadvantages:** Lowest-common-denominator structured-output invocation requires adapter-level JSON extraction + Pydantic validation (`INV-008`).
- **9. Selected Approach:** **Option A — `AIProviderPort` with External, Local, and Offline Modes.**
- **10. Reasons:** Prevents both vendor lock-in and evaluation failures when API keys are absent (`ASM-006`).
- **11. Security Implications:** Adapters enforce TLS, strip credentials from logs, accept **only redacted inputs** (`INV-006`), and document that external retention depends on provider contractual terms (`SEC-015`).
- **12. Performance Implications:** Enforces strict per-call `timeout_ms`, connection pooling via `httpx.AsyncClient`, circuit breaker, and bounded jittered retries (`NFR-022`).
- **13. Alternatives Rejected:** Option B (hardcoded SDK couples core safety logic to one vendor and fails offline tests).
- **14. Future Reconsideration Conditions:** Add provider-specific batch-API async pricing adapters if offline overnight replay volumes justify 50% batch discounts.
