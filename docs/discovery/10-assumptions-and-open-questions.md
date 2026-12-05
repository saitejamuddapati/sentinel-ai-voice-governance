# 10 – Assumptions, Open Questions and Source Document Inconsistencies

**Document Purpose:** Record all provisional working assumptions (`ASM-001`..`ASM-020`), unresolved stakeholder questions (`OQ-001`..`OQ-018`), and source-document inconsistencies (`DOC-INC-001`..`DOC-INC-002`). Every non-Yubi number is explicitly marked as an engineering assumption.

---

## 1. Open Questions Requiring Yubi Clarification (`OQ-001`..`OQ-018`)

| ID | Open Question | Importance | Architectural Impact | Working Assumption | Blocks Dev? | Clarification Path |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **OQ-001** | Does Yubi expect raw audio ingestion or structured text transcripts? | **Critical** | Raw audio needs ASR/diarization; transcripts keep focus on safety & invariant verification. | `ASM-001` | **No** | Challenge Q&A / mentor review. |
| **OQ-002** | Is post-call auditing sufficient for the initial platform? | **Critical** | Post-call supports async durable queues and full multi-turn context. | `ASM-002` | **No** | Challenge Q&A. |
| **OQ-003** | Is real-time / mid-call monitoring required? | **Critical** | Real-time requires sub-second streaming WebSockets and live intervention APIs. | `ASM-002` | **No** | Challenge Q&A. |
| **OQ-004** | Are agent tool-call / action logs available from upstream voice agents (e.g., YuVoice)? | **High** | Determines whether unauthorized actions can be verified via concrete `AgentAction` logs vs. inferred from text. | `ASM-003` | **No** | Inspect sample datasets / Yubi mentors. |
| **OQ-005** | Will evaluation use Yubi-provided datasets? | **High** | Affects adapter schema mapping and runner CLI inputs. | `ASM-004` | **No** | Review evaluation instructions. |
| **OQ-006** | Are sample policy definitions available from Yubi? | **High** | Aligns rule taxonomy with Yubi financial workflows. | `ASM-005` | **No** | Ask Yubi mentors. |
| **OQ-007** | Is there a required detection methodology (rules-only vs. LLM vs. hybrid)? | **High** | Governs evaluator pipeline and external API profile. | `ASM-006` | **No** | Challenge Q&A. |
| **OQ-008** | Is there a standardized reference evaluation dataset / benchmark? | **Medium** | Needed for standardized precision/recall comparison. | `ASM-004` | **No** | Challenge Q&A. |
| **OQ-009** | Is calling an external LLM API permitted during evaluation? | **Critical** | Evaluation sandbox may restrict outbound internet or lack API keys. | `ASM-006` | **No** | Challenge Q&A. |
| **OQ-010** | Are local/self-hosted models preferred over external APIs? | **High** | Affects compute profile (CPU/GPU) and PII boundary. | `ASM-006` | **No** | Challenge Q&A. |
| **OQ-011** | Is there a specific expected REST/CLI API contract? | **Medium** | Affects integration test and harness compatibility. | `ASM-004` | **No** | Challenge rubric review. |
| **OQ-012** | What is the expected peak workload (burst arrival rate & daytime distribution)? | **High** | Governs queue buffer depth and worker elasticity. | `ASM-007`, `ASM-020` | **No** | Yubi engineering clarification. |
| **OQ-013** | What is the expected transcript size (turns, duration, max payload)? | **Medium** | Governs chunking, memory caps, and token estimates. | `ASM-008`, `ASM-009` | **No** | Sample dataset inspection. |
| **OQ-014** | What specifically does Yubi consider a policy violation across its voice workflows? | **High** | Refines lending/collections/support rule packs. | `ASM-005` | **No** | Yubi compliance clarification. |
| **OQ-015** | How should uncertain or borderline cases be scored/handled? | **Medium** | Determines threshold routing between `NO_VIOLATION_DETECTED`, `UNCERTAIN`, and escalation. | `ASM-010` + `INV-015` | **No** | Evaluation rubric check. |
| **OQ-016** | Are multiple languages (e.g., Hindi, Hinglish, regional Indian languages) expected? | **High** | Impacts tokenizer, PII detection, and semantic evaluation (`YuVoice` lists multi-language features). | `ASM-011` | **No** | Yubi engineering clarification. |
| **OQ-017** | What is the expected data retention period and applicable regulatory jurisdiction? | **Medium** | Governs retention purge and statutory compliance obligations. | `ASM-017` | **No** | Yubi legal/compliance clarification. |
| **OQ-018** | Are integration credentials, sandbox APIs, or YuVoice/YuCI webhook schemas available? | **Medium** | Determines native connector scope vs. generic adapter. | `ASM-004` | **No** | Yubi coordinators. |
| **OQ-019** | Do upstream voice platforms emit cryptographically signed or tamper-evident `AgentAction` and `authorization_context` events, or only unverified JSON logs? | **High** | Determines whether tool-authorization provenance can be verified cryptographically (`UPSTREAM_SIGNED_VERIFIED`) vs. recorded as `AUTHENTICATED_CHANNEL_UNSIGNED` / `UPSTREAM_ASSERTED` (`FR-043`). | `ASM-003`: Support optional `event_signature`; never claim cryptographic verification unless verified upstream. | **No** | Yubi engineering / sample schema review. |

---

## 2. Reconciled Working Assumptions Register (`ASM-001`..`ASM-020`)

All assumptions below are **provisional working baselines**—never presented as official Yubi mandates:

- **`ASM-001`:** Initial MVP consumes structured completed-call text transcripts rather than raw telephony audio.
- **`ASM-002`:** Post-call continuous auditing is sufficient for MVP; mid-call streaming is deferred while keeping canonical event schemas extensible.
- **`ASM-003`:** Upstream platforms may omit `agent_actions`; SENTINEL audits actions when provided and sets `coverage_status=ACTIONS_UNAVAILABLE` when omitted (separately from `TRANSCRIPT_INCOMPLETE`).
- **`ASM-004`:** No proprietary YuVoice/YuCI API credentials exist for the challenge; SENTINEL exposes a vendor-neutral REST/batch contract plus pluggable input adapters.
- **`ASM-005`:** Illustrative FSI policy packs serve as configurable starter policies (`FR-015`), never hardcoded in engine code (`YUBI-006`).
- **`ASM-006`:** Evaluation environments may lack internet or paid LLM keys; therefore, SENTINEL's 3-minute one-command E2E suite (`YUBI-008`) works out-of-the-box in deterministic + offline/local mode while supporting external LLM adapters via config.
- **`ASM-007`:** 100,000 calls/day (`~1.16 calls/sec` 24h mean) concentrates into a provisional **10-hour business-day distribution (`~2.78 calls/sec`)**, with a **5×–10× daily-mean stress baseline (`~6–12 calls/sec`)**.
- **`ASM-008`:** Average call lasts 3–5 minutes (~25–40 turns); P95 ~10 minutes (~80–120 turns).
- **`ASM-009`:** Maximum single-call synthetic payload is capped provisionally at **500 turns / 1 MB**.
- **`ASM-010`:** Normal-load queue-to-completion audit latency is provisionally targeted at **P95 ≤ 30 seconds**.
- **`ASM-011`:** Primary MVP language is English (`en-IN`/`en-US`), with explicit language-detection escalation (`UNSUPPORTED_LANGUAGE`, `INV-015`) for unsupported/code-mixed transcripts. *(Collision resolved: tenant topology moved to `ASM-019`.)*
- **`ASM-012`:** Track 1 deterministic pipeline provisional service-time target: **P95 ≤ 50 ms** per standard call.
- **`ASM-013`:** Individual hybrid audit service time (when contextual AI runs) provisional target: **P50 ≤ 2.0 s, P95 ≤ 5.0 s, P99 ≤ 10.0 s**.
- **`ASM-014`:** Production stateless API availability target provisionally set at **≥ 99.9%**.
- **`ASM-015`:** Contextual AI evaluator consumes provisionally ~1,500–4,000 input tokens and ~300–600 output tokens per evaluated call.
- **`ASM-016`:** Policies applicable to a call are evaluated via consolidated deterministic + batched contextual passes rather than N independent LLM calls per policy.
- **`ASM-017`:** Statutory obligations (India DPDP Act 2023, PCI-DSS, GDPR, EU AI Act high-risk duties, RBI directions) depend on actual deployment jurisdiction and require Yubi legal confirmation.
- **`ASM-018`:** All development, testing, and challenge evaluation datasets use 100% synthetic or anonymized data—zero real customer PII or secrets.
- **`ASM-019`:** Provisional tenant topology modeled at **5–50 active voice agents** and **10–30 active policies** per tenant *(newly assigned unique ID replacing previous `ASM-011` collision)*.
- **`ASM-020`:** Separate short-burst stress benchmark modeled provisionally at **25 calls/second** to verify queue buffering and backpressure recovery *(newly assigned unique ID)*.

---

## 3. Source Document Inconsistencies (`DOC-INC-001`, `DOC-INC-002`)

| ID | Source Location | Discrepancy Observed | Handling Decision |
| :--- | :--- | :--- | :--- |
| **`DOC-INC-001`** | Assignment Page 2 | Problem 4 illustrative example references a **"Low-Latency Smart Order Router"**, contradicting Page 1's **"AI Voice Agent Safety & Invariant Verification"**. | **Excluded.** SENTINEL strictly follows Page 1's Problem Statement 4. |
| **`DOC-INC-002`** | Assignment Page 2 | References **"Problem 7"** and **"Problem 10"** despite only five problem statements existing. | **Excluded.** Treated as template numbering artifacts. |
