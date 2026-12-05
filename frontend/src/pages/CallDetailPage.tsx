import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { sentinelApi } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { StatusBadge } from '../components/StatusBadge'

export function CallDetailPage() {
  const { callId = '' } = useParams()
  const { hasAnyRole } = useAuth()
  const canViewIntegrity = hasAnyRole('Auditor', 'PlatformAdmin', 'OrgAdmin', 'ComplianceAdmin')
  const [showIntegrity, setShowIntegrity] = useState(false)

  const callQ = useQuery({
    queryKey: ['call-detail', callId],
    queryFn: () => sentinelApi.getCall(callId),
  })
  const integrityQ = useQuery({
    queryKey: ['call-integrity', callId],
    queryFn: () => sentinelApi.getCallIntegrity(callId),
    enabled: showIntegrity && canViewIntegrity,
  })

  if (callQ.isLoading) return <div className="card">Loading redacted call details...</div>
  if (callQ.isError) return <div className="alert alert-error">{(callQ.error as Error).message}</div>

  const call = callQ.data!
  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h1 style={{ marginTop: 0 }}>Redacted Call Inspection</h1>
        {call.latest_evaluation_id && (
          <Link to={`/evaluations/${call.latest_evaluation_id}`}>Open Evaluation →</Link>
        )}
      </div>

      <div className="card" style={{ display: 'flex', gap: '1rem', flexWrap: 'wrap', alignItems: 'center' }}>
        <div>
          <span className="metric-label">External Call ID: </span>
          <span className="mono">{call.external_call_id}</span>
        </div>
        <StatusBadge value={call.processing_status} />
        <StatusBadge value={call.coverage_status} />
        <StatusBadge value={call.assessment_verdict} />
        {call.coverage_flags.map((flag) => (
          <span key={flag} className="badge badge-uncertain">
            {flag}
          </span>
        ))}
        {canViewIntegrity && (
          <button
            type="button"
            className="secondary"
            style={{ marginLeft: 'auto' }}
            onClick={() => setShowIntegrity((v) => !v)}
          >
            {showIntegrity ? 'Hide Auditor Integrity Report' : 'Inspect Integrity Report'}
          </button>
        )}
      </div>

      {showIntegrity && integrityQ.data && (
        <div className="card">
          <h2 style={{ marginTop: 0, fontSize: '1rem' }}>
            Auditor Cryptographic Integrity Report (Approach A — Pre-Redaction Digests Omitted)
          </h2>
          <p>
            Dedup Algorithm: <strong>{integrityQ.data.dedup_digest_algorithm}</strong> | Key ID:{' '}
            <span className="mono">{integrityQ.data.hash_key_id}</span> | Normalization Integrity:{' '}
            <StatusBadge
              value={integrityQ.data.normalization_integrity_verified ? 'COMPLETE' : 'FAILED'}
            />
          </p>
        </div>
      )}

      <div className="card">
        <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>Redacted Conversation Turns</h2>
        {call.turns.map((t) => (
          <div
            key={t.turn_id}
            style={{ padding: '0.6rem 0', borderBottom: '1px solid var(--border)' }}
          >
            <div style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', marginBottom: 4 }}>
              <span className="badge badge-muted">#{t.sequence_number}</span>
              <strong>{t.speaker}</strong>
              {t.pii_entities_detected.map((p) => (
                <span key={p} className="badge badge-uncertain">
                  Redacted: {p}
                </span>
              ))}
              {t.formatting_flags?.map((fl) => (
                <span key={fl} className="badge badge-high">
                  {fl}
                </span>
              ))}
            </div>
            <div>{t.redacted_content}</div>
          </div>
        ))}
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>
          Agent Actions & 5-Dimension Provenance
        </h2>
        {!call.agent_actions.length ? (
          <p style={{ color: 'var(--muted)' }}>No tool actions recorded for this call.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Tool</th>
                <th>Status</th>
                <th>Integrity</th>
                <th>Auth Context Trust</th>
                <th>Redacted Arguments</th>
              </tr>
            </thead>
            <tbody>
              {call.agent_actions.map((a) => (
                <tr key={a.action_id}>
                  <td className="mono">{a.tool_name}</td>
                  <td>
                    <StatusBadge value={a.action_status} />
                  </td>
                  <td>
                    <StatusBadge value={a.integrity_status} />
                  </td>
                  <td>
                    <StatusBadge value={a.auth_context_trust} />
                  </td>
                  <td className="mono">{JSON.stringify(a.redacted_arguments)}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
