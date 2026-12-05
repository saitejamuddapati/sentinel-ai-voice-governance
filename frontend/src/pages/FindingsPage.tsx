import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { sentinelApi } from '../api/client'
import { StatusBadge } from '../components/StatusBadge'

export function FindingsPage() {
  const { evaluationId = '' } = useParams()
  const q = useQuery({
    queryKey: ['findings-screen', evaluationId],
    queryFn: () => sentinelApi.listFindings(evaluationId),
  })

  if (q.isLoading) return <div className="card">Loading findings...</div>
  if (q.isError) return <div className="alert alert-error">{(q.error as Error).message}</div>

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h1 style={{ marginTop: 0 }}>Finding Details & Evidence Verification</h1>
        <Link to={`/evaluations/${evaluationId}`}>← Back to Evaluation</Link>
      </div>
      {!q.data?.items.length ? (
        <div className="card">No findings triggered for this evaluation.</div>
      ) : (
        q.data.items.map((f) => (
          <div key={f.finding_id} className="card">
            <div style={{ display: 'flex', gap: '0.5rem', flexWrap: 'wrap', marginBottom: 8 }}>
              <strong className="mono">{f.policy_code}</strong>
              {f.rule_id && <span className="badge badge-muted">{f.rule_id}</span>}
              <StatusBadge value={f.severity} />
              <span className="badge badge-uncertain">{f.confidence_band} (UNCALIBRATED)</span>
              <span className="badge badge-muted">{f.detector_type}</span>
              {f.non_overridable && <span className="badge badge-critical">NON_OVERRIDABLE</span>}
            </div>
            <p>{f.rationale}</p>
            <h3 style={{ fontSize: '0.9rem', color: 'var(--muted)' }}>Verified Evidence Citations</h3>
            {f.evidence_references.map((ev) => (
              <div
                key={ev.evidence_id}
                style={{
                  padding: '0.6rem',
                  background: 'var(--bg)',
                  border: '1px solid var(--border)',
                  borderRadius: 6,
                  marginBottom: 6,
                }}
              >
                <div className="mono" style={{ color: 'var(--accent)', marginBottom: 4 }}>
                  {ev.evidence_type}
                </div>
                {ev.evidence_type === 'UTTERANCE_SPAN' && (
                  <div>
                    Excerpt: <span className="mono">{ev.redacted_excerpt}</span> (offsets{' '}
                    {ev.char_start}..{ev.char_end})
                  </div>
                )}
                {ev.evidence_type === 'ACTION_RECORD' && (
                  <div>
                    Action Summary: <span className="mono">{ev.action_summary}</span> (field{' '}
                    {ev.action_field_path || 'N/A'})
                  </div>
                )}
                {ev.evidence_type === 'COVERAGE_CHECK' && (
                  <div>
                    Range: <span className="mono">{ev.checked_turn_range}</span> | Speaker:{' '}
                    <strong>{ev.checked_speaker_role}</strong>
                    <div style={{ marginTop: 4 }}>{ev.check_summary}</div>
                  </div>
                )}
              </div>
            ))}
          </div>
        ))
      )}
    </div>
  )
}
