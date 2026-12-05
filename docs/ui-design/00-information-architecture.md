# 00 – Frontend Information Architecture & Visual Rules

**Document Purpose:** Define SENTINEL's React 19 + TypeScript + Vite UI information architecture (`Workstream K`, `ADR-003`, `ADR-018`), navigation hierarchy, responsive behavior, and mandatory anti-automation-bias visual safeguards (`NFR-018`, `NFR-019`).

---

## 1. Navigation Structure & Role Visibility

```text
SENTINEL Governance Console
├── /login                           (Public — JWT authentication)
├── /overview                        (All authenticated roles — Safety & pipeline KPIs)
├── /incidents                       (SafetyReviewer, ComplianceAdmin, OrgAdmin, Auditor)
│   └── /incidents/:id               (Human Review Workspace — Evidence + Verdicts)
├── /calls                           (SafetyReviewer, ComplianceAdmin, OrgAdmin, Auditor)
│   └── /calls/:id                   (Conversation Explorer + Redacted Turns & Actions)
│       └── /evaluations/:id         (Evaluation Details — 4-Axis State + Policy Coverage)
│           └── /findings/:id        (Finding Details — Cited Evidence & Rule/Model Info)
├── /policies                        (ComplianceAdmin, OrgAdmin, Auditor)
│   └── /policies/:id/versions       (Policy Version History — Content vs Lifecycle)
├── /agents                          (OrgAdmin, IntegrationDev, ComplianceAdmin, Auditor)
├── /performance                     (PlatformAdmin, OrgAdmin, Auditor)
├── /settings/integrations           (OrgAdmin, IntegrationDev)
└── /settings/users                  (OrgAdmin, PlatformAdmin)
```

---

## 2. Core UI/UX Rules & Anti-Automation-Bias Safeguards

1. **Four-Axis Status Clarity (Never Collapsed to "SAFE"):**
   - Every call/evaluation header renders **four distinct badges**: `Processing Status`, `Assessment Verdict` (`NO_VIOLATION_DETECTED` | `VIOLATION_DETECTED` | `UNCERTAIN` | `NOT_EVALUATED`), `Coverage Status` (`COMPLETE` | `TRANSCRIPT_INCOMPLETE` | `ACTIONS_UNAVAILABLE` | `UNSUPPORTED_LANGUAGE`), and `Incident Status`.
2. **Uncertainty & Coverage Warnings Always Prominent:**
   - `COMPLETED_DEGRADED`, `FAILED`, `TRANSCRIPT_INCOMPLETE`, `ACTIONS_UNAVAILABLE`, and `UNCERTAIN_UNVERIFIED_PROVENANCE` display an unmistakable amber/red banner above verdict summaries—never hidden inside collapsed accordions.
3. **Uncalibrated Confidence Warning (`INV-018`):**
   - Any AI `confidence_band` displays an inline `UNCALIBRATED` badge tooltip explaining it is an ordinal indicator, not a statistical probability.
4. **Severity Visual Hierarchy:**
   - `CRITICAL` (Crimson `#B91C1C`), `HIGH` (Orange `#C2410C`), `MEDIUM` (Amber `#B45309`), `LOW` (Slate Blue `#1D4ED8`), `NONE` (Neutral Gray).
5. **Evidence Highlighting & XSS Safety (`SEC-013`):**
   - `UTTERANCE_SPAN` citations highlight matching redacted substrings inside the transcript timeline; `ACTION_RECORD` citations jump to the correlated tool card; `COVERAGE_CHECK` citations render a dedicated absence-verification banner (`checked_turn_range`). All text rendered via React JSX escaping (zero `dangerouslySetInnerHTML`).
6. **Cursor-Paginated Tables, Filters & Responsiveness:**
   - Cursor-paginated tables (`cursor`, `limit`: `25`/`50`/`100`, envelope `{items, next_cursor, has_more}`) supporting multi-filter query params (`severity`, `assessment_verdict`, `coverage_status`, `incident_status`, `voice_agent_id`, date range) with deterministic ordering. Desktop-first 2-pane review layout collapses cleanly to stacked cards on tablet/mobile (`<1024px`).
