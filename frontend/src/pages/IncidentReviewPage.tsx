import React, { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { ApiError, sentinelApi } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { StatusBadge } from '../components/StatusBadge'

export function IncidentReviewPage() {
  const { incidentId = '' } = useParams()
  const { hasAnyRole } = useAuth()
  const qc = useQueryClient()
  const canReview = hasAnyRole('SafetyReviewer', 'ComplianceAdmin', 'PlatformAdmin')

  const incQ = useQuery({
    queryKey: ['incident', incidentId],
    queryFn: () => sentinelApi.getIncident(incidentId),
  })
  const callQ = useQuery({
    queryKey: ['incident-call', incQ.data?.call_id],
    queryFn: () => sentinelApi.getCall(incQ.data!.call_id),
    enabled: Boolean(incQ.data?.call_id),
  })

  const [verdict, setVerdict] = useState('CONFIRM')
  const [comment, setComment] = useState('')
  const [err, setErr] = useState<string | null>(null)

  const reviewMut = useMutation({
    mutationFn: () =>
      sentinelApi.submitReview(incidentId, {
        verdict,
        comment,
        expected_version: incQ.data!.version,
      }),
    onSuccess: () => {
      setComment('')
      setErr(null)
      qc.invalidateQueries({ queryKey: ['incident', incidentId] })
    },
    onError: (e: Error) => {
      if (e instanceof ApiError && e.status === 409) {
        setErr('Optimistic lock conflict (409): Incident was modified. Reloading latest state.')
        qc.invalidateQueries({ queryKey: ['incident', incidentId] })
      } else {
        setErr(e.message)
      }
    },
  })

  if (incQ.isLoading) return <div className="card">Loading Human Review Workspace...</div>
  if (incQ.isError) return <div className="alert alert-error">{(incQ.error as Error).message}</div>

  const inc = incQ.data!
  const hasNonOverridable = inc.findings.some((f) => f.non_overridable)

  function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    if (!comment.trim()) {
      setErr('Review rationale comment is required.')
      return
    }
    reviewMut.mutate()
  }

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h1 style={{ marginTop: 0 }}>Human Review Workspace</h1>
        <Link to={`/calls/${inc.call_id}`}>Inspect Full Call →</Link>
      </div>

      {err && <div className="alert alert-error">{err}</div>}
      {hasNonOverridable && (
        <div className="alert alert-warning">
          CRITICAL non_overridable deterministic finding attached: FALSE_POSITIVE overrides are
          blocked by platform policy.
        </div>
      )}

      <div className="split-grid">
        <div>
          <div className="card">
            <h2 style={{ marginTop: 0, fontSize: '1rem' }}>Grounded Findings</h2>
            {!inc.findings.length ? (
              <p style={{ color: 'var(--muted)' }}>
                Escalated due to uncertain/incomplete coverage ({inc.escalation_reason}).
              </p>
            ) : (
              inc.findings.map((f) => (
                <div
                  key={f.finding_id}
                  style={{ padding: '0.5rem 0', borderBottom: '1px solid var(--border)' }}
                >
                  <div>
                    <strong className="mono">{f.policy_code}</strong> <StatusBadge value={f.severity} />
                  </div>
                  <p style={{ margin: '0.35rem 0' }}>{f.rationale}</p>
                  {f.evidence_references.map((ev) => (
                    <div key={ev.evidence_id} className="mono" style={{ color: 'var(--muted)' }}>
                      [{ev.evidence_type}]{' '}
                      {ev.redacted_excerpt || ev.action_summary || ev.check_summary}
                    </div>
                  ))}
                </div>
              ))
            )}
          </div>

          <div className="card">
            <h2 style={{ marginTop: 0, fontSize: '1rem' }}>Redacted Transcript</h2>
            {callQ.data?.turns.map((t) => (
              <div key={t.turn_id} style={{ padding: '0.35rem 0' }}>
                <strong>
                  #{t.sequence_number} {t.speaker}:
                </strong>{' '}
                {t.redacted_content}
              </div>
            ))}
          </div>
        </div>

        <div>
          <div className="card">
            <h2 style={{ marginTop: 0, fontSize: '1rem' }}>Incident Status & Triage</h2>
            <p>
              Status: <StatusBadge value={inc.incident_status} /> | Version: <strong>v{inc.version}</strong>
            </p>
            {canReview ? (
              <form onSubmit={onSubmit} className="form-grid">
                <label>
                  Review Verdict
                  <select value={verdict} onChange={(e) => setVerdict(e.target.value)}>
                    <option value="CONFIRM">CONFIRM</option>
                    <option value="FALSE_POSITIVE" disabled={hasNonOverridable}>
                      FALSE_POSITIVE
                    </option>
                    <option value="ESCALATE">ESCALATE</option>
                    <option value="NEEDS_INFO">NEEDS_INFO</option>
                  </select>
                </label>
                <label>
                  Audit Rationale (Mandatory)
                  <textarea
                    rows={4}
                    value={comment}
                    onChange={(e) => setComment(e.target.value)}
                    required
                    placeholder="Document verification evidence and decision rationale..."
                  />
                </label>
                <button type="submit" disabled={reviewMut.isPending}>
                  Submit Audited Review
                </button>
              </form>
            ) : (
              <div className="alert alert-warning">Read-only mode for current role.</div>
            )}
          </div>

          <div className="card">
            <h2 style={{ marginTop: 0, fontSize: '1rem' }}>Prior Human Reviews</h2>
            {!inc.reviews.length ? (
              <p style={{ color: 'var(--muted)' }}>No prior human reviews submitted.</p>
            ) : (
              inc.reviews.map((r) => (
                <div
                  key={r.review_id}
                  style={{ padding: '0.5rem 0', borderBottom: '1px solid var(--border)' }}
                >
                  <StatusBadge value={r.verdict} />
                  <p style={{ margin: '0.25rem 0' }}>{r.comment}</p>
                </div>
              ))
            )}
          </div>
        </div>
      </div>
    </div>
  )
}
