import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { sentinelApi } from '../api/client'
import { StatusBadge } from '../components/StatusBadge'

export function CallsPage() {
  const [cursor, setCursor] = useState<string | null>(null)
  const [procFilter, setProcFilter] = useState('')
  const [covFilter, setCovFilter] = useState('')

  const query = useQuery({
    queryKey: ['calls', cursor, procFilter, covFilter],
    queryFn: () =>
      sentinelApi.listCalls({
        cursor,
        processing_status: procFilter || undefined,
        coverage_status: covFilter || undefined,
      }),
  })

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Conversation Explorer</h1>
      <div className="card" style={{ display: 'flex', gap: '1rem', alignItems: 'flex-end' }}>
        <label style={{ flex: 1 }}>
          Processing Status
          <select
            value={procFilter}
            onChange={(e) => {
              setCursor(null)
              setProcFilter(e.target.value)
            }}
          >
            <option value="">All</option>
            <option value="COMPLETED">COMPLETED</option>
            <option value="COMPLETED_DEGRADED">COMPLETED_DEGRADED</option>
            <option value="QUARANTINED_DLQ">QUARANTINED_DLQ</option>
            <option value="EVALUATION_INTEGRITY_ERROR">EVALUATION_INTEGRITY_ERROR</option>
          </select>
        </label>
        <label style={{ flex: 1 }}>
          Coverage Status
          <select
            value={covFilter}
            onChange={(e) => {
              setCursor(null)
              setCovFilter(e.target.value)
            }}
          >
            <option value="">All</option>
            <option value="COMPLETE">COMPLETE</option>
            <option value="TRANSCRIPT_INCOMPLETE">TRANSCRIPT_INCOMPLETE</option>
            <option value="ACTIONS_UNAVAILABLE">ACTIONS_UNAVAILABLE</option>
            <option value="UNSUPPORTED_LANGUAGE">UNSUPPORTED_LANGUAGE</option>
          </select>
        </label>
        <button
          type="button"
          className="secondary"
          onClick={() => {
            setProcFilter('')
            setCovFilter('')
            setCursor(null)
          }}
        >
          Reset
        </button>
      </div>

      <div className="card">
        {query.isLoading ? (
          <p>Loading redacted calls...</p>
        ) : query.isError ? (
          <div className="alert alert-error">{(query.error as Error).message}</div>
        ) : !query.data?.items.length ? (
          <p style={{ color: 'var(--muted)' }}>No calls match the selected filters.</p>
        ) : (
          <>
            <table>
              <thead>
                <tr>
                  <th>Call ID</th>
                  <th>External Call Token</th>
                  <th>Processing</th>
                  <th>Coverage</th>
                  <th>Verdict</th>
                  <th>Evaluation</th>
                  <th>Accepted</th>
                </tr>
              </thead>
              <tbody>
                {query.data.items.map((c) => (
                  <tr key={c.call_id}>
                    <td className="mono">
                      <Link to={`/calls/${c.call_id}`}>{c.call_id.slice(0, 8)}</Link>
                    </td>
                    <td className="mono">{c.external_call_id}</td>
                    <td>
                      <StatusBadge value={c.processing_status} />
                    </td>
                    <td>
                      <StatusBadge value={c.coverage_status} />
                    </td>
                    <td>
                      <StatusBadge value={c.assessment_verdict} />
                    </td>
                    <td>
                      {c.latest_evaluation_id ? (
                        <Link to={`/evaluations/${c.latest_evaluation_id}`}>Inspect Evaluation</Link>
                      ) : (
                        'Pending'
                      )}
                    </td>
                    <td>{new Date(c.accepted_at).toLocaleString()}</td>
                  </tr>
                ))}
              </tbody>
            </table>
            <div style={{ marginTop: '0.75rem', display: 'flex', gap: '0.5rem' }}>
              {cursor && (
                <button type="button" className="secondary" onClick={() => setCursor(null)}>
                  First Page
                </button>
              )}
              {query.data.has_more && query.data.next_cursor && (
                <button type="button" onClick={() => setCursor(query.data!.next_cursor)}>
                  Next Page →
                </button>
              )}
            </div>
          </>
        )}
      </div>
    </div>
  )
}
