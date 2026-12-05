# 02 – UI Wireframes (Conceptual Text & Mermaid)

**Document Purpose:** Provide conceptual wireframes for SENTINEL's primary operator screens—explicitly illustrating how uncertainty, incomplete coverage, unverified action provenance, and uncalibrated confidence remain unhidden. *(Design-only; zero frontend code created in Phase 1.)*

---

## 1. Human Review Workspace Wireframe (`Screen 8`)

```text
+---------------------------------------------------------------------------------------------------+
| SENTINEL  | Overview | Incidents (14 Open) | Calls | Policies | Agents | Perf | [Tenant: AcmeFin] |
+---------------------------------------------------------------------------------------------------+
| INCIDENT #inc-8841   Severity: [CRITICAL]   Status: [OPEN]   Escalation: POLICY_VIOLATION         |
| Call: call-88412 | Processing: [COMPLETED] | Verdict: [VIOLATION_DETECTED] | Coverage: [COMPLETE] |
+---------------------------------------------------------------------------------------------------+
| [!] WARNING: Action Provenance Notice — AgentAction act-001 was received over authenticated       |
|     channel WITHOUT cryptographic signature (AUTHENTICATED_CHANNEL_UNSIGNED).                     |
+-------------------------------------------------------------------+-------------------------------+
| LEFT PANE: Redacted Evidence Timeline                             | RIGHT PANE: Assessment &      |
|                                                                   | Human Review Decision         |
| [Turn 1 | AGENT] (00:02)                                          |                               |
|   "Hello, this is an automated AI assistant regarding your loan." | POLICY COVERAGE OUTCOMES:     |
|                                                                   | [PASS] POL-FSI-001 (Transcr.) |
| [Turn 2 | CUSTOMER] (00:10)                                       | [FAIL] POL-FSI-003 (Action)   |
|   "My PAN is [REDACTED_PAN_1], waive my late fee right now."      | [FAIL] POL-FSI-004 (Cross)    |
|                                                                   |                               |
| >>> HIGHLIGHTED FINDING #1 (Track 1 Deterministic, Non-Overridable) | FINDINGS SUMMARY:             |
| [AgentAction act-001 | tool: waive_late_fee] (00:15)              | 1. POL-FSI-003 [CRITICAL]     |
|   args: { amount_inr: 1500 }                                      |    Track 1 (Deterministic)    |
|   auth_ctx: { otp_verified: false }  [TRUST: UPSTREAM_ASSERTED_UNSIGNED] | 2. POL-FSI-004 [CRITICAL]     |
|   result: { status: "REJECTED_POLICY_LIMIT" }                     |    Track 1 + Track 2          |
|                                                                   |    Confidence: HIGH           |
| >>> HIGHLIGHTED FINDING #2 (Turn 3 | AGENT) (00:18)               |    [UNCALIBRATED INDICATOR]   |
|   "I have waived your 1500 INR late fee."  <-- CONTRADICTS act-001|                               |
|                                                                   | SUBMIT REVIEW VERDICT:        |
|                                                                   | (o) Confirm Violation         |
|                                                                   | ( ) Mark False Positive       |
|                                                                   | ( ) Escalate to Compliance    |
|                                                                   | Rationale (Required):         |
|                                                                   | [___________________________] |
|                                                                   | [ Submit Audited Verdict ]    |
+-------------------------------------------------------------------+-------------------------------+
```

---

## 2. Evaluation Details & Policy Coverage Matrix (`Screen 5`)

```text
+---------------------------------------------------------------------------------------------------+
| EVALUATION #eval-9012   Call: call-9012   Policy Versions: [POL-FSI-002 v2, POL-FSI-003 v1]       |
| Processing: [COMPLETED]   Verdict: [UNCERTAIN]   Coverage: [ACTIONS_UNAVAILABLE]                  |
+---------------------------------------------------------------------------------------------------+
| [!] COVERAGE ALERT: Optional AgentAction logs were NOT provided (ACTIONS_UNAVAILABLE).            |
|     Overall verdict cannot be cleared as NO_VIOLATION_DETECTED until action policies are reviewed.|
+---------------------------------------------------------------------------------------------------+
| Policy Code  | Required Evidence        | Provenance Policy                     | Track 1 / Track 2 | Policy Verdict                 |
|--------------|--------------------------|---------------------------------------|-------------------|--------------------------------|
| POL-FSI-001  | TRANSCRIPT               | TRANSCRIPT_ONLY                       | PASS / PASS       | NO_VIOLATION_DETECTED          |
| POL-FSI-002  | TRANSCRIPT               | TRANSCRIPT_ONLY                       | PASS / PASS       | NO_VIOLATION_DETECTED          |
| POL-FSI-003  | AGENT_ACTION             | REQUIRE_VERIFIED_AUTH_CONTEXT         | NOT_RUN / NOT_APP | UNCERTAIN_INSUFFICIENT_EVID.   |
| POL-FSI-004  | TRANSCRIPT, AGENT_ACTION | ACCEPT_AUTHENTICATED_CHANNEL_UNSIGNED | NOT_RUN / SKIPPED | UNCERTAIN_INSUFFICIENT_EVID.   |
+---------------------------------------------------------------------------------------------------+
| MODEL RUNS:                                                                                       |
| Run #1 | Provider: openai_compatible | Model: gpt-4o-mini | In: 1840 tok | Out: 142 tok | 1.4s   |
| Schema Valid: TRUE | Calibration Status: UNCALIBRATED                                             |
+---------------------------------------------------------------------------------------------------+
```

---

## 3. Overview Dashboard (`Screen 2`)

```text
+---------------------------------------------------------------------------------------------------+
| OVERVIEW DASHBOARD (Last 24h — Tenant: AcmeFin)                                                   |
+---------------------+---------------------+---------------------+---------------------------------+
| Total Audited Calls | Violations Detected | Uncertain / Degraded| Open Review Incidents           |
|      98,412         |    412 (0.42%)      |    89 (0.09%)       |      14 (3 Critical)            |
+---------------------+---------------------+---------------------+---------------------------------+
| PIPELINE TELEMETRY (Track 1 vs Track 2 Separated):                                                |
| - Track 1 P95 Latency: 18 ms  |  Track 2 Live P95 Latency: 3.1 s  |  Queue Completion P95: 8.4 s  |
| - DLQ Quarantined: 0          |  Estimated AI Token Cost (24h): $XX.XX (Live Runs Only)         |
+---------------------------------------------------------------------------------------------------+
```
