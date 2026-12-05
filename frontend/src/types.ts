export interface ProblemDetails {
  type: string
  title: string
  status: number
  detail: string
  instance?: string | null
  trace_id?: string | null
}

export interface TokenResponse {
  access_token: string
  token_type: string
  expires_in: number
  tenant_id: string
  roles: string[]
  email?: string | null
  tenant_slug?: string | null
}

export interface AnalyticsOverview {
  total_calls: number
  violation_count: number
  uncertain_count: number
  degraded_count: number
  open_incidents: number
  p95_audit_latency_ms: number | null
  p50_audit_latency_ms?: number | null
  queue_depth?: number
  model_run_count?: number
}

export interface VoiceAgent {
  voice_agent_id: string
  tenant_id: string
  external_agent_key: string
  name: string
  domain: string
  assigned_policy_ids: string[]
  allowed_tool_catalog?: string[] | null
  status: string
  created_at: string
}

export interface CallSummary {
  call_id: string
  tenant_id: string
  voice_agent_id: string
  external_call_id: string
  processing_status: string
  coverage_status: string
  coverage_flags: string[]
  assessment_verdict?: string | null
  latest_evaluation_id?: string | null
  accepted_at: string
  completed_at?: string | null
}

export interface RedactedTurn {
  turn_id: string
  external_turn_id?: string | null
  sequence_number: number
  speaker: string
  redacted_content: string
  redacted_content_sha256: string
  pii_entities_detected: string[]
  formatting_flags?: string[]
  timestamp?: string | null
}

export interface PersistedAgentAction {
  action_id: string
  external_action_id: string
  tool_name: string
  requested_action?: string | null
  action_status: string
  redacted_arguments: Record<string, unknown>
  redacted_authorization_context?: Record<string, unknown> | null
  redacted_action_result?: Record<string, unknown> | null
  source_auth_mode: string
  source_identity: string
  integrity_status: string
  signature_key_id?: string | null
  signature_algorithm?: string | null
  canonical_payload_version?: string | null
  event_nonce?: string | null
  signature_verified_at?: string | null
  auth_context_trust: string
  timestamp?: string | null
}

export interface CallDetail extends CallSummary {
  redacted_metadata: Record<string, unknown>
  turns: RedactedTurn[]
  agent_actions: PersistedAgentAction[]
}

export interface CallIntegrityReport {
  call_id: string
  dedup_digest_algorithm: string
  normalization_integrity_verified: boolean
  hash_key_id: string
  redacted_turn_digests: { turn_id: string; redacted_content_sha256: string }[]
  action_integrity_summary: {
    action_id: string
    integrity_status: string
    signature_key_id?: string | null
    signature_algorithm?: string | null
    canonical_payload_version?: string | null
    signature_verified_at?: string | null
  }[]
}

export interface PolicyCoverageOutcome {
  policy_id: string
  policy_version_id: string
  policy_code: string
  required_evidence_types: string[]
  minimum_provenance_policy: string
  evidence_satisfied: boolean
  provenance_satisfied: boolean
  missing_evidence_types: string[]
  missing_provenance_reasons: string[]
  track1_outcome: string
  track2_outcome?: string | null
  policy_verdict: string
}

export interface ModelRun {
  model_run_id: string
  provider: string
  model_name: string
  prompt_template_version: string
  input_tokens: number
  output_tokens: number
  latency_ms: number
  schema_valid: boolean
  outcome_status: string
  error_code?: string | null
  created_at: string
}

export interface EvaluationDetail {
  evaluation_id: string
  call_id: string
  policy_version_ids: string[]
  processing_status: string
  assessment_verdict: string
  coverage_status: string
  overall_severity: string
  confidence_band: string
  calibration_status: string
  detector_version: string
  policy_coverage_outcomes: PolicyCoverageOutcome[]
  model_runs: ModelRun[]
  created_at: string
  completed_at?: string | null
}

export interface EvidenceReference {
  evidence_id: string
  evidence_type: 'UTTERANCE_SPAN' | 'ACTION_RECORD' | 'COVERAGE_CHECK' | string
  turn_id?: string | null
  redacted_excerpt?: string | null
  char_start?: number | null
  char_end?: number | null
  action_id?: string | null
  action_summary?: string | null
  action_field_path?: string | null
  checked_turn_range?: string | null
  checked_speaker_role?: string | null
  check_summary?: string | null
}

export interface FindingDetail {
  finding_id: string
  policy_id: string
  policy_version_id: string
  policy_code: string
  rule_id?: string | null
  detector_type: string
  severity: string
  confidence_band: string
  non_overridable: boolean
  rationale: string
  evidence_references: EvidenceReference[]
  created_at: string
}

export interface IncidentSummary {
  incident_id: string
  call_id: string
  evaluation_id: string
  incident_status: string
  severity: string
  escalation_reason: string
  version: number
  created_at: string
}

export interface HumanReview {
  review_id: string
  incident_id: string
  verdict: string
  comment: string
  created_at: string
}

export interface IncidentDetail extends IncidentSummary {
  evaluation: EvaluationDetail
  findings: FindingDetail[]
  reviews: HumanReview[]
}

export interface PolicySummary {
  policy_id: string
  policy_code: string
  name: string
  category: string
  active_version_id?: string | null
  created_at: string
}

export interface PolicyVersionSummary {
  policy_version_id: string
  policy_id: string
  policy_code: string
  version_number: number
  severity_default: string
  lifecycle_status: string
  required_evidence_types: string[]
  minimum_provenance_policy: string
  deterministic_rules: Record<string, unknown>[]
  semantic_criteria?: Record<string, unknown> | null
  content_hash: string
  created_at: string
}

export interface SigningKey {
  signing_key_id: string
  tenant_id: string
  voice_agent_id?: string | null
  key_id: string
  algorithm: string
  status: string
  valid_from: string
  expires_at?: string | null
  created_at: string
}

export interface UserSummary {
  user_id: string
  tenant_id: string
  email: string
  roles: string[]
  status: string
  created_at: string
}

export interface CursorPage<T> {
  items: T[]
  next_cursor: string | null
  has_more: boolean
}
