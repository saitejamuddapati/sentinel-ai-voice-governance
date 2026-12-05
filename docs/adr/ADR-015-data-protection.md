# ADR-015: Sensitive Data Storage and Redaction

- **1. Decision ID:** `ADR-015`
- **2. Title:** Layered Deterministic + Pluggable NLP Redaction (`PiiDetectorPort`) with Redacted-First Storage
- **3. Status:** Accepted (Phase 1)
- **4. Context:** `INV-006`, `FR-012`, `FR-013`, `SEC-009`, `SEC-010` mandate detecting configured PII/financial secrets (`PAN`, `Aadhaar`, `IFSC`, `UPI`, `OTP`, `CVV`, `Luhn` cards, phone, email, secrets) and redacting them before external AI calls and operational logging, while supporting offline 3-min execution (`YUBI-008`).
- **5. Problem:** Select a PII engine that is accurate, fast, extensible, and does not stall the 3-min Docker demo with large NLP model downloads.
- **6. Options Considered:** (A) `PiiDetectorPort` interface with default **Layered Deterministic Recognizer** (regex + Luhn/Verhoeff checksums + context-window keywords) + optional **Microsoft Presidio `2.2.366` / spaCy `3.8.x`** adapter when NLP weights are enabled; (B) Mandatory large transformer NER download at startup; (C) External cloud DLP API.
- **7. Advantages:** Option A runs deterministically at <5ms/call in default/offline Docker mode, supports Presidio NLP enrichment seamlessly for production, preserves deterministic offset maps (`[REDACTED_PAN_1]`), and stores `redacted_content` as the primary text exposed to Track 2 and UI.
- **8. Disadvantages:** Default deterministic mode relies on pattern/checksum/context rules and may miss unstructured person names unless the optional Presidio/spaCy adapter is enabled (`INV-006` explicitly notes no universal guarantee).
- **9. Selected Approach:** **Option A — `PiiDetectorPort` (Fast Deterministic Core Default + Optional Presidio/spaCy Adapter) + Redacted-First Persistence.**
- **10. Reasons:** Balances zero-external-leakage offline speed (`YUBI-008`) with extensible enterprise NER (`REF-016`).
- **11. Security Implications:** Track 2 AI and application logs receive strictly `redacted_content`; canonical unredacted text (if retained per `FR-014`) is isolated/encrypted separately or omitted in strict-minimization mode.
- **12. Performance Implications:** Deterministic core adds <5ms per 40-turn call; avoids heavy CPU/RAM spikes in `TEST-003`.
- **13. Alternatives Rejected:** Option B (slow startup & large container size risking 180s deadline); Option C (sends raw PII to yet another external cloud API, contradicting `INV-006`).
- **14. Future Reconsideration Conditions:** Enable Presidio `2.2.366` + `en_core_web_sm`/`lg` in dedicated worker image profile when production NER name-entity recall is required.
