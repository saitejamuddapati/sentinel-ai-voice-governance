import type {
  AnalyticsOverview,
  CallDetail,
  CallIntegrityReport,
  CallSummary,
  CursorPage,
  EvaluationDetail,
  FindingDetail,
  HumanReview,
  IncidentDetail,
  IncidentSummary,
  PolicySummary,
  PolicyVersionSummary,
  ProblemDetails,
  SigningKey,
  TokenResponse,
  UserSummary,
  VoiceAgent,
} from '../types'

export class ApiError extends Error {
  status: number
  problem: ProblemDetails | null

  constructor(status: number, detail: string, problem: ProblemDetails | null = null) {
    super(detail)
    this.status = status
    this.problem = problem
  }
}

let tokenGetter: () => string | null = () => null

export function setAuthTokenGetter(getter: () => string | null): void {
  tokenGetter = getter
}

async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const headers = new Headers(init.headers)
  if (!headers.has('Content-Type') && init.body) {
    headers.set('Content-Type', 'application/json')
  }
  const tok = tokenGetter()
  if (tok && !headers.has('Authorization')) {
    headers.set('Authorization', `Bearer ${tok}`)
  }

  const res = await fetch(path, { ...init, headers })
  const text = await res.text()
  let parsed: unknown = null
  if (text) {
    try {
      parsed = JSON.parse(text)
    } catch {
      parsed = null
    }
  }

  if (!res.ok) {
    const problem = (parsed && typeof parsed === 'object' ? parsed : null) as ProblemDetails | null
    const detail = problem?.detail || (text && !parsed ? text.slice(0, 200) : `HTTP ${res.status}`)
    throw new ApiError(res.status, detail, problem)
  }
  return parsed as T
}

export const sentinelApi = {
  login: (payload: { tenant_slug: string; email: string; password: string }) =>
    apiFetch<TokenResponse>('/api/v1/auth/login', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  registerWorkspace: (payload: {
    organization_name: string
    tenant_slug: string
    email: string
    password: string
    authority_profile: string
    seed_defaults: boolean
  }) =>
    apiFetch<TokenResponse>('/api/v1/auth/register-workspace', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  ingestBatchCalls: (payload: { calls: Array<Record<string, unknown>> }) =>
    apiFetch<{
      accepted_count: number
      duplicate_count: number
      results: Array<{
        ingestion_id: string
        call_id: string
        processing_status: string
        duplicate: boolean
      }>
    }>('/api/v1/calls/ingest/batch', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  overview: () => apiFetch<AnalyticsOverview>('/api/v1/analytics/overview'),
  readyz: () => apiFetch<{ status: string; checks: Record<string, string> }>('/readyz'),

  listAgents: (cursor?: string | null) =>
    apiFetch<CursorPage<VoiceAgent>>(
      `/api/v1/integrations/agents${cursor ? `?cursor=${encodeURIComponent(cursor)}` : ''}`,
    ),
  createAgent: (payload: {
    external_agent_key: string
    name: string
    domain: string
    assigned_policy_ids?: string[]
    allowed_tool_catalog?: string[]
  }) =>
    apiFetch<VoiceAgent>('/api/v1/integrations/agents', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  createCredential: (payload: { scopes: string[]; voice_agent_id?: string; expires_in_days?: number }) =>
    apiFetch<{ credential_id: string; api_key: string; key_prefix: string }>(
      '/api/v1/integrations/credentials',
      { method: 'POST', body: JSON.stringify(payload) },
    ),

  listSigningKeys: () => apiFetch<CursorPage<SigningKey>>('/api/v1/integrations/signing-keys'),
  createSigningKey: (payload: { key_id: string; public_key: string; voice_agent_id?: string | null }) =>
    apiFetch<SigningKey>('/api/v1/integrations/signing-keys', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  listCalls: (params: { cursor?: string | null; processing_status?: string; coverage_status?: string } = {}) => {
    const q = new URLSearchParams()
    if (params.cursor) q.set('cursor', params.cursor)
    if (params.processing_status) q.set('processing_status', params.processing_status)
    if (params.coverage_status) q.set('coverage_status', params.coverage_status)
    const qs = q.toString()
    return apiFetch<CursorPage<CallSummary>>(`/api/v1/calls${qs ? `?${qs}` : ''}`)
  },
  getCall: (callId: string) => apiFetch<CallDetail>(`/api/v1/calls/${callId}`),
  getCallIntegrity: (callId: string) =>
    apiFetch<CallIntegrityReport>(`/api/v1/calls/${callId}/integrity`),

  getEvaluation: (evalId: string) => apiFetch<EvaluationDetail>(`/api/v1/evaluations/${evalId}`),
  listFindings: (evalId: string, cursor?: string | null) =>
    apiFetch<CursorPage<FindingDetail>>(
      `/api/v1/evaluations/${evalId}/findings${cursor ? `?cursor=${encodeURIComponent(cursor)}` : ''}`,
    ),

  listIncidents: (params: { cursor?: string | null; status?: string; severity?: string } = {}) => {
    const q = new URLSearchParams()
    if (params.cursor) q.set('cursor', params.cursor)
    if (params.status) q.set('status', params.status)
    if (params.severity) q.set('severity', params.severity)
    const qs = q.toString()
    return apiFetch<CursorPage<IncidentSummary>>(`/api/v1/incidents${qs ? `?${qs}` : ''}`)
  },
  getIncident: (incidentId: string) => apiFetch<IncidentDetail>(`/api/v1/incidents/${incidentId}`),
  submitReview: (
    incidentId: string,
    payload: { verdict: string; comment: string; expected_version: number },
  ) =>
    apiFetch<HumanReview>(`/api/v1/incidents/${incidentId}/reviews`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  listPolicies: () => apiFetch<CursorPage<PolicySummary>>('/api/v1/policies'),
  createPolicy: (payload: Record<string, unknown>) =>
    apiFetch<PolicyVersionSummary>('/api/v1/policies', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  listPolicyVersions: (policyId: string) =>
    apiFetch<CursorPage<PolicyVersionSummary>>(`/api/v1/policies/${policyId}/versions`),
  transitionPolicyVersion: (
    policyVersionId: string,
    payload: { target_status: string; rationale: string },
  ) =>
    apiFetch<PolicyVersionSummary>(`/api/v1/policy-versions/${policyVersionId}/lifecycle`, {
      method: 'POST',
      body: JSON.stringify(payload),
    }),

  listUsers: () => apiFetch<CursorPage<UserSummary>>('/api/v1/users'),
  createUser: (payload: { email: string; password: string; roles: string[] }) =>
    apiFetch<UserSummary>('/api/v1/users', {
      method: 'POST',
      body: JSON.stringify(payload),
    }),
  updateUserRoles: (userId: string, payload: { roles?: string[]; status?: string }) =>
    apiFetch<UserSummary>(`/api/v1/users/${userId}/roles`, {
      method: 'PATCH',
      body: JSON.stringify(payload),
    }),
}
