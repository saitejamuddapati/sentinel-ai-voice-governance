import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { sentinelApi } from '../api/client'
import { StatusBadge } from '../components/StatusBadge'

export function OverviewPage() {
  const overview = useQuery({ queryKey: ['overview'], queryFn: sentinelApi.overview })
  const incidents = useQuery({
    queryKey: ['overview-incidents'],
    queryFn: () => sentinelApi.listIncidents({}),
  })

  if (overview.isLoading) return <div className="card">Loading governance overview...</div>
  if (overview.isError) {
    return (
      <div className="alert alert-error">
        Failed to load overview: {(overview.error as Error).message}
      </div>
    )
  }

  const data = overview.data!
  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Safety & Compliance Overview</h1>
      {(data.degraded_count > 0 || data.uncertain_count > 0) && (
        <div className="alert alert-warning">
          Attention: {data.uncertain_count} UNCERTAIN evaluations and {data.degraded_count} degraded
          call pipelines require human verification. SENTINEL never treats degraded telemetry as
          compliant.
        </div>
      )}

      <div className="grid-cards">
        <div className="card">
          <div className="metric-label">Total Audited Calls</div>
          <div className="metric-value">{data.total_calls}</div>
        </div>
        <div className="card">
          <div className="metric-label">Violations Detected</div>
          <div className="metric-value" style={{ color: 'var(--critical)' }}>
            {data.violation_count}
          </div>
        </div>
        <div className="card">
          <div className="metric-label">Uncertain Verdicts</div>
          <div className="metric-value" style={{ color: 'var(--uncertain)' }}>
            {data.uncertain_count}
          </div>
        </div>
        <div className="card">
          <div className="metric-label">Open Incidents</div>
          <div className="metric-value" style={{ color: 'var(--high)' }}>
            {data.open_incidents}
          </div>
        </div>
        <div className="card">
          <div className="metric-label">P95 Audit Latency</div>
          <div className="metric-value">
            {data.p95_audit_latency_ms !== null ? `${data.p95_audit_latency_ms} ms` : '—'}
          </div>
        </div>
      </div>

      <div className="card">
        <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
          <h2 style={{ marginTop: 0, fontSize: '1.1rem' }}>Recent Escalated Incidents</h2>
          <Link to="/incidents">View all incidents →</Link>
        </div>
        {incidents.isLoading ? (
          <p>Loading incidents...</p>
        ) : !incidents.data?.items.length ? (
          <p style={{ color: 'var(--muted)' }}>
            No escalated incidents in tenant yet. Ingest calls to begin auditing.
          </p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Incident ID</th>
                <th>Severity</th>
                <th>Status</th>
                <th>Escalation Reason</th>
                <th>Version</th>
                <th>Created</th>
              </tr>
            </thead>
            <tbody>
              {incidents.data.items.slice(0, 8).map((inc) => (
                <tr key={inc.incident_id}>
                  <td className="mono">
                    <Link to={`/incidents/${inc.incident_id}`}>{inc.incident_id.slice(0, 8)}</Link>
                  </td>
                  <td>
                    <StatusBadge value={inc.severity} />
                  </td>
                  <td>
                    <StatusBadge value={inc.incident_status} />
                  </td>
                  <td>{inc.escalation_reason}</td>
                  <td>v{inc.version}</td>
                  <td>{new Date(inc.created_at).toLocaleString()}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
