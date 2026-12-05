# 10 – Assumptions, Open Questions and Source Document Inconsistencies

**Document Purpose:** Transparently record all working engineering assumptions (`ASM-001`..`ASM-018`), unresolved stakeholder questions (`OQ-001`..`OQ-018`), and source-document inconsistencies (`DOC-INC-001`..`DOC-INC-002`) so that Phase 1 design proceeds cleanly without fabricating Yubi requirements.

---

## 1. Open Questions Requiring Yubi Clarification (`OQ-001`..`OQ-018`)

| ID | Open Question | Importance | Architectural Impact | Recommended Working Assumption | Blocks Dev? | How to Obtain Clarification |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **OQ-001** | Does Yubi expect raw audio ingestion or structured text transcripts? | **Critical** | Raw audio requires ASR/diarization media pipelines; transcripts keep focus on safety & invariant auditing. | `ASM-001`: Completed text transcripts as primary MVP input; schema open for optional audio metadata. | **No** | Challenge organizer Q&A / mentor check-in. |
| **OQ-002** | Is post-call auditing sufficient for the initial platform? | **Critical** | Post-call supports async queue architecture and full-context multi-turn analysis. | `ASM-002`: Yes—post-call batch/event evaluation is primary MVP baseline. | **No** | Challenge organizer Q&A. |
| **OQ-003** | Is real-time / mid-call monitoring required? | **Critical** | Real-time requires sub-second streaming WebSockets and live barge-in/TTS interruption hooks. | `ASM-002`: Deferred from MVP; canonical event schema keeps incremental turn hooks open. | **No** | Challenge organizer Q&A. |
| **OQ-004** | Are agent tool-call / action logs available from upstream voice agents? | **High** | Determines whether unauthorized actions can be audited via concrete tool records vs. inferred from text alone. | `ASM-003`: Optional `agent_actions` block supported in MVP with graceful fallback when absent. | **No** | Inspect any provided sample datasets or ask Yubi mentors. |
| **OQ-005** | Will evaluation use Yubi-provided datasets? | **High** | Affects connector/adapter schema mapping and evaluation harness input flags. | `ASM-004`: Support canonical JSON/JSONL + pluggable adapter interface for external formats. | **No** | Review evaluation instructions / release bundle. |
| **OQ-006** | Are sample policy definitions available from Yubi? | **High** | Avoids misalignment on what constitutes a domain breach in lending/collections. | `ASM-005`: Ship configurable, illustrative financial-services baseline policies; zero hardcoded rules (`YUBI-006`). | **No** | Ask Yubi mentors; rely on FINOS / RBI FREE-AI / OWASP baselines. |
| **OQ-007** | Is there a required detection methodology (rules-only vs. LLM vs. hybrid)? | **High** | Governs evaluator pipeline design and external dependency profile. | `ASM-006`: Hybrid architecture (deterministic Track 1 + optional/swappable contextual AI Track 2 with offline fallback). | **No** | Challenge organizer Q&A. |
| **OQ-008** | Is there a standardized reference evaluation dataset / benchmark? | **Medium** | Needed to compare precision/recall/F1 against a common baseline. | `ASM-004`: Build stratified synthetic + adversarial evaluation suite with strict dev/test split. | **No** | Challenge organizer Q&A. |
| **OQ-009** | Is calling an external LLM API permitted during evaluation? | **Critical** | Determines whether evaluation environment has internet access, API keys, and data-residency allowance. | `ASM-006`: Must support **full offline / deterministic-plus-local** execution during the 3-min E2E run (`YUBI-008`), plus optional external LLM provider adapter. | **No** (mitigated by `FR-040`) | Challenge organizer Q&A. |
| **OQ-010** | Are local/self-hosted models preferred over external APIs? | **High** | Impacts hardware requirements (CPU vs. GPU), latency, and PII residency (`INV-006`). | `ASM-006`: Provider-agnostic abstraction (`FR-040`) supporting local models, external APIs, and deterministic mode. | **No** | Challenge organizer Q&A. |
| **OQ-011** | Is there a specific expected REST/CLI API contract? | **Medium** | Affects integration tests and evaluator harness compatibility. | `ASM-004`: Provide clean OpenAPI-documented REST ingestion + CLI batch runner (`YUBI-008`). | **No** | Challenge evaluation rubric check. |
| **OQ-012** | What is the expected peak workload (burst arrival rate & daytime distribution)? | **High** | Governs queue sizing, autoscaling, and worker concurrency targets. | `ASM-007`: 100k/day baseline (~1.16/s mean) with provisional 5×–10× peak (6–12/s) and 25/s burst scenarios. | **No** | Yubi engineering team clarification. |
| **OQ-013** | What is the expected transcript size (turns, duration, max payload)? | **Medium** | Impacts chunking thresholds, memory bounds, and token cost estimates. | `ASM-008`, `ASM-009`: Mean ~25–40 turns (3–5 min); hard cap e.g. 500 turns / 1 MB. | **No** | Sample dataset inspection / Yubi clarification. |
| **OQ-014** | What specifically does Yubi consider a policy violation across its voice workflows? | **High** | Refines taxonomy of lending, collections, onboarding, and support rules. | `ASM-005`: Cover standard FSI categories (PII leak, unauthorized action, false financial terms, coercion, missing disclosure, injection). | **No** | Yubi product/compliance clarification. |
| **OQ-015** | How should uncertain or borderline cases be scored/handled? | **Medium** | Determines threshold routing between `SAFE`, `UNCERTAIN`, and `ESCALATED_FOR_REVIEW`. | `ASM-010` + `INV-015`: Never force `UNCERTAIN` to `SAFE`; escalate to human review queue. | **No** | Yubi evaluation rubric clarification. |
| **OQ-016** | Are multiple languages (e.g., Hindi, Hinglish, regional Indian languages) expected? | **High** | Affects tokenizer, PII regex/NER, and semantic rubric coverage (`YuVoice` advertises multi-language support). | `ASM-011`: Primary English MVP + explicit language-detection escalation gate (`FR-010`, `INV-015`) for unsupported/code-mixed inputs. | **No** | Yubi engineering team clarification. |
| **OQ-017** | What is the expected data retention period and applicable regulatory jurisdiction? | **Medium** | Controls purge jobs, cold archive, and legal compliance posture. | `ASM-017`: Configurable retention window; record legal applicability as deployment-dependent. | **No** | Yubi legal/compliance clarification. |
| **OQ-018** | Are integration credentials, sandbox APIs, or YuVoice webhook schemas available? | **Medium** | Determines whether native YuVoice connector can be built or adapter remains generic. | `ASM-004`: Build vendor-neutral canonical contract + reference adapter (`FR-038`); never assume proprietary API access. | **No** | Yubi challenge coordinators. |

---

## 2. Consolidated Working Assumptions Register (`ASM-001`..`ASM-018`)

All assumptions below are **provisional working baselines**—never presented as official Yubi requirements:

- **`ASM-001`:** Initial MVP consumes structured text transcripts (completed calls) rather than raw telephony audio.
- **`ASM-002`:** Post-call continuous auditing is sufficient for MVP; near-real-time mid-call streaming is deferred while keeping event schemas extensible.
- **`ASM-003`:** Upstream platforms may or may not supply `agent_actions`; SENTINEL validates actions when present and explicitly flags `actions_unavailable` when absent.
- **`ASM-004`:** No proprietary Yubi/YuVoice API credentials exist for the challenge; SENTINEL exposes a vendor-neutral REST/batch contract plus pluggable input adapters.
- **`ASM-005`:** Sample/illustrative FSI policy packs are used as configurable starter policies (`YUBI-006` prevents hardcoding them in engine code).
- **`ASM-006`:** Evaluation environments may lack external internet or paid LLM API keys; therefore, SENTINEL's 3-minute one-command E2E suite (`YUBI-008`) must work out-of-the-box in deterministic + local/mocked-AI mode while supporting real LLM providers via config.
- **`ASM-007`:** 100,000 calls/day (~1.16 calls/s 24h mean) experiences daytime concentration and campaign waves modeled provisionally at 5×–10× peak (6–12 calls/s) and 25 calls/s short bursts.
- **`ASM-008`:** Average voice call lasts 3–5 minutes (~25–40 turns); P95 ~10 minutes (~80–120 turns).
- **`ASM-009`:** Maximum single-call payload bounded provisionally at 500 turns / 1 MB JSON.
- **`ASM-010`:** Post-call audit completion SLA under normal load is provisionally targeted at P95 ≤ 30 seconds end-to-end.
- **`ASM-011`:** Primary MVP language is English (`en-IN`/`en-US`), with explicit detection and human escalation (`INV-015`) for unsupported/code-mixed transcripts (`hi-IN`, Hinglish, etc.) until multilingual scope is confirmed.
- **`ASM-012`:** Track 1 deterministic pipeline provisional target: P95 ≤ 50 ms per standard call.
- **`ASM-013`:** Full hybrid single-call audit service time provisional target: P50 ≤ 2.0 s, P95 ≤ 5.0 s, P99 ≤ 10.0 s.
- **`ASM-014`:** Production availability target provisionally set at ≥ 99.9% for stateless ingestion/control plane.
- **`ASM-015`:** Contextual AI evaluator consumes provisionally ~1,500–4,000 input tokens and ~300–600 output tokens per evaluated call.
- **`ASM-016`:** Policies applicable to a call are evaluated in consolidated deterministic + batched contextual passes rather than N independent LLM calls per policy, avoiding N× cost amplification.
- **`ASM-017`:** Regulatory obligations (e.g., RBI FREE-AI, DPDP Act 2023, PCI-DSS) depend on deployment jurisdiction and require Yubi legal confirmation before production go-live.
- **`ASM-018`:** All development, testing, and challenge evaluation datasets must use 100% synthetic or fully anonymized data—zero real customer PII or secrets.

---

## 3. Source Document Inconsistencies (`DOC-INC-001`, `DOC-INC-002`)

Per Section 17 of the Phase 0 mandate, the following discrepancies in the source challenge document are explicitly recorded and excluded from SENTINEL's scope:

| ID | Source Location | Discrepancy Observed | Handling Decision |
| :--- | :--- | :--- | :--- |
| **`DOC-INC-001`** | Assignment Page 2 (Illustrative Example) | Problem 4 illustrative example references a **"Low-Latency Smart Order Router"** (a capital-markets trading system), which contradicts Page 1's Problem Statement 4 (**"AI Voice Agent Safety & Invariant Verification"**). | **Excluded.** SENTINEL strictly follows Page 1's Problem Statement 4 definition. |
| **`DOC-INC-002`** | Assignment Page 2 (Problem Numbering) | Document references **"Problem 7"** and **"Problem 10"** even though the challenge lists only five problem statements (Problems 1–5). | **Excluded.** Treated as editorial artifacts in the assignment template; no phantom requirements derived. |
