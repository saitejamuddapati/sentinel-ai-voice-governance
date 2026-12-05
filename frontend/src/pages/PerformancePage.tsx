import { useQuery } from '@tanstack/react-query'
import { sentinelApi } from '../api/client'
import { StatusBadge } from '../components/StatusBadge'

export function PerformancePage() {
  const overview = useQuery({ queryKey: ['perf-overview'], queryFn: sentinelApi.overview })
  const ready = useQuery({ queryKey: ['readyz'], queryFn: sentinelApi.readyz })

  const d = overview.data
  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Pipeline Performance & Readiness Monitoring</h1>
      <div className="grid-cards">
        <div className="card">
          <div className="metric-label">P50 Audit Latency</div>
          <div className="metric-value">
            {d?.p50_audit_latency_ms !== null && d?.p50_audit_latency_ms !== undefined
              ? `${d.p50_audit_latency_ms} ms`
              : '—'}
          </div>
        </div>
        <div className="card">
          <div className="metric-label">P95 Audit Latency</div>
          <div className="metric-value">
            {d?.p95_audit_latency_ms !== null && d?.p95_audit_latency_ms !== undefined
              ? `${d.p95_audit_latency_ms} ms`
              : '—'}
          </div>
        </div>
        <div className="card">
          <div className="metric-label">Outbox Queue Depth</div>
          <div className="metric-value">{d?.queue_depth ?? 0}</div>
        </div>
        <div className="card">
          <div className="metric-label">Track 2 Model Runs</div>
          <div className="metric-value">{d?.model_run_count ?? 0}</div>
        </div>
        <div className="card">
          <div className="metric-label">Degraded / DLQ Calls</div>
          <div className="metric-value">{d?.degraded_count ?? 0}</div>
        </div>
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>Infrastructure Dependency Readiness</h2>
        {ready.isLoading ? (
          <p>Probing /readyz...</p>
        ) : ready.isError ? (
          <div className="alert alert-error">Readiness check failed: {(ready.error as Error).message}</div>
        ) : (
          <div>
            Status: <StatusBadge value={ready.data?.status === 'ok' ? 'ACTIVE' : 'DEGRADED'} />
            <ul>
              {Object.entries(ready.data?.checks || {}).map(([k, v]) => (
                <li key={k} className="mono">
                  {k}: {v}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  )
}
