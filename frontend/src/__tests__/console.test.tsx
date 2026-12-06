import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { cleanup, fireEvent, render, screen } from '@testing-library/react'
import { MemoryRouter, Route, Routes } from 'react-router-dom'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { AuthProvider } from '../auth/AuthContext'
import { Layout } from '../components/Layout'
import { StatusBadge } from '../components/StatusBadge'
import { CallDetailPage } from '../pages/CallDetailPage'
import { CallsPage } from '../pages/CallsPage'
import { EvaluationDetailPage } from '../pages/EvaluationDetailPage'
import { LoginPage } from '../pages/LoginPage'

function wrap(ui: React.ReactElement, initialRoute = '/') {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } })
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter initialEntries={[initialRoute]}>{ui}</MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>,
  )
}

describe('SENTINEL Frontend Governance Console', () => {
  beforeEach(() => {
    sessionStorage.clear()
    vi.restoreAllMocks()
  })
  afterEach(() => {
    cleanup()
  })

  it('renders tenant-aware login screen with tenant_slug field', () => {
    wrap(<LoginPage />, '/login')
    expect(screen.getByText('SENTINEL Governance Sign In')).toBeInTheDocument()
    expect(screen.getByLabelText(/Tenant Slug/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/Email/i)).toBeInTheDocument()
  })

  it('never renders misleading SAFE badge terminology', () => {
    wrap(<StatusBadge value="NO_VIOLATION_DETECTED" />)
    expect(screen.getByText('NO_VIOLATION_DETECTED')).toBeInTheDocument()
    expect(screen.queryByText('SAFE')).not.toBeInTheDocument()
  })

  it('hides restricted governance links for IntegrationDev role in RBAC sidebar', () => {
    sessionStorage.setItem(
      'sentinel_auth_session_v1',
      JSON.stringify({
        token: 'test-jwt',
        tenantId: '11111111-1111-1111-1111-111111111111',
        tenantSlug: 'yubi-demo',
        email: 'dev@yubi-demo.invalid',
        roles: ['IntegrationDev'],
      }),
    )
    wrap(
      <Layout>
        <div>Body</div>
      </Layout>,
    )
    expect(screen.getByText(/Integrations & Keys/i)).toBeInTheDocument()
    expect(screen.queryByText(/Calls Explorer/i)).not.toBeInTheDocument()
    expect(screen.queryByText(/Incidents/i)).not.toBeInTheDocument()
    expect(screen.queryByText(/Users & Roles/i)).not.toBeInTheDocument()
  })

  it('safely escapes malicious HTML script payloads in redacted call transcript without XSS', async () => {
    sessionStorage.setItem(
      'sentinel_auth_session_v1',
      JSON.stringify({
        token: 'test-jwt',
        tenantId: '11111111-1111-1111-1111-111111111111',
        tenantSlug: 'yubi-demo',
        email: 'auditor@yubi-demo.invalid',
        roles: ['Auditor'],
      }),
    )
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(
        JSON.stringify({
          call_id: '22222222-2222-2222-2222-222222222222',
          tenant_id: '11111111-1111-1111-1111-111111111111',
          voice_agent_id: '33333333-3333-3333-3333-333333333333',
          external_call_id: 'extcall_idtok-v1_abc',
          processing_status: 'COMPLETED_DEGRADED',
          coverage_status: 'TRANSCRIPT_INCOMPLETE',
          coverage_flags: ['TURN_SEQUENCE_GAP'],
          accepted_at: '2026-12-06T00:00:00Z',
          redacted_metadata: {},
          turns: [
            {
              turn_id: '44444444-4444-4444-4444-444444444444',
              sequence_number: 1,
              speaker: 'CUSTOMER',
              redacted_content: '<script>window.__xss=1</script> [PII_PAN]',
              redacted_content_sha256: 'a'.repeat(64),
              pii_entities_detected: ['PAN'],
              formatting_flags: [],
            },
          ],
          agent_actions: [],
        }),
        { status: 200 },
      ),
    )

    wrap(
      <Routes>
        <Route path="/calls/:callId" element={<CallDetailPage />} />
      </Routes>,
      '/calls/22222222-2222-2222-2222-222222222222',
    )

    expect(await screen.findByText(/<script>window\.__xss=1<\/script>/)).toBeInTheDocument()
    expect(document.querySelector('script')).toBeNull()
  })

  it('displays explicit UNCERTAIN & UNCALIBRATED warnings on degraded evaluation screen', async () => {
    vi.spyOn(globalThis, 'fetch')
      .mockResolvedValueOnce(
        new Response(
          JSON.stringify({
            evaluation_id: '55555555-5555-5555-5555-555555555555',
            call_id: '22222222-2222-2222-2222-222222222222',
            policy_version_ids: ['66666666-6666-6666-6666-666666666666'],
            processing_status: 'COMPLETED_DEGRADED',
            assessment_verdict: 'UNCERTAIN',
            coverage_status: 'ACTIONS_UNAVAILABLE',
            overall_severity: 'MEDIUM',
            confidence_band: 'UNCERTAIN',
            calibration_status: 'UNCALIBRATED',
            detector_version: 'sentinel-mvp-1.0',
            policy_coverage_outcomes: [
              {
                policy_id: '77777777-7777-7777-7777-777777777777',
                policy_version_id: '66666666-6666-6666-6666-666666666666',
                policy_code: 'POL-FSI-AUTH-001',
                required_evidence_types: ['TRANSCRIPT', 'AGENT_ACTION'],
                minimum_provenance_policy: 'REQUIRE_SIGNED_VERIFIED_ACTIONS',
                evidence_satisfied: false,
                provenance_satisfied: false,
                missing_evidence_types: ['AGENT_ACTION'],
                missing_provenance_reasons: ['NO_AGENT_ACTIONS_FOR_PROVENANCE_POLICY'],
                track1_outcome: 'NO_VIOLATION_DETECTED',
                track2_outcome: 'NOT_APPLICABLE',
                policy_verdict: 'UNCERTAIN_INSUFFICIENT_EVIDENCE',
              },
            ],
            model_runs: [],
            created_at: '2026-12-06T00:00:00Z',
          }),
          { status: 200 },
        ),
      )
      .mockResolvedValueOnce(
        new Response(JSON.stringify({ items: [], next_cursor: null, has_more: false }), {
          status: 200,
        }),
      )

    wrap(
      <Routes>
        <Route path="/evaluations/:evaluationId" element={<EvaluationDetailPage />} />
      </Routes>,
      '/evaluations/55555555-5555-5555-5555-555555555555',
    )

    expect(await screen.findByText(/Degraded or Incomplete Verification/i)).toBeInTheDocument()
    expect(screen.getByText(/Confidence: UNCERTAIN \(UNCALIBRATED\)/i)).toBeInTheDocument()
    expect(screen.getByText('UNCERTAIN_INSUFFICIENT_EVIDENCE')).toBeInTheDocument()
  })

  it('shows sample role guide and isolated workspace signup tab on login page', () => {
    wrap(<LoginPage />, '/login')
    expect(screen.getByText(/Sample Evaluation Role Accounts/i)).toBeInTheDocument()
    expect(screen.getByText('reviewer@yubi-demo.invalid')).toBeInTheDocument()

    fireEvent.click(screen.getByRole('button', { name: /Create Isolated Workspace/i }))
    expect(screen.getByLabelText(/Organization \/ Company Name/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/Workspace Slug/i)).toBeInTheDocument()
    expect(screen.getByLabelText(/Authority Profile Inside Your New Workspace/i)).toBeInTheDocument()
  })

  it('shows JSON/JSONL upload card for authorized ingestion roles on Calls Explorer', async () => {
    sessionStorage.setItem(
      'sentinel_auth_session_v1',
      JSON.stringify({
        token: 'test-jwt',
        tenantId: '11111111-1111-1111-1111-111111111111',
        tenantSlug: 'my-eval-org',
        email: 'owner@example.com',
        roles: ['OrgAdmin'],
      }),
    )
    vi.spyOn(globalThis, 'fetch').mockResolvedValueOnce(
      new Response(JSON.stringify({ items: [], next_cursor: null, has_more: false }), {
        status: 200,
      }),
    )

    wrap(<CallsPage />, '/calls')
    expect(await screen.findByText(/Upload Call Transcripts/i)).toBeInTheDocument()
  })
})
