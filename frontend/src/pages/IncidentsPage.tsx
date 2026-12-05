import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { sentinelApi } from '../api/client'
import { StatusBadge } from '../components/StatusBadge'

export function IncidentsPage() {
  const [statusFilter, setStatusFilter] = useState('')
  const [severityFilter, setSeverityFilter] = useState('')
  const [cursor, setCursor] = useState<string | null>(null)

  const q = useQuery({
    queryKey: ['incidents', cursor, statusFilter, severityFilter],
    queryFn: () =>
      sentinelApi.listIncidents({
        cursor,
        status: statusFilter || undefined,
        severity: severityFilter || undefined,
      }),
  })

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Incident Management Queue</h1>
      <div className="card" style={{ display: 'flex', gap: '1rem', alignItems: 'flex-end' }}>
        <label style={{ flex: 1 }}>
          Incident Status
          <select
            value={statusFilter}
            onChange={(e) => {
              setCursor(null)
              setStatusFilter(e.target.value)
            }}
          >
            <option value="">All</option>
            <option value="OPEN">OPEN</option>
            <option value="IN_REVIEW">IN_REVIEW</option>
            <option value="CONFIRMED">CONFIRMED</option>
            <option value="FALSE_POSITIVE">FALSE_POSITIVE</option>
            <option value="ESCALATED">ESCALATED</option>
          </select>
        </label>
        <label style={{ flex: 1 }}>
          Severity
          <select
            value={severityFilter}
            onChange={(e) => {
              setCursor(null)
              setSeverityFilter(e.target.value)
            }}
          >
            <option value="">All</option>
            <option value="CRITICAL">CRITICAL</option>
            <option value="HIGH">HIGH</option>
            <option value="MEDIUM">MEDIUM</option>
            <option value="LOW">LOW</option>
          </select>
        </label>
      </div>

      <div className="card">
        {q.isLoading ? (
          <p>Loading incident queue...</p>
        ) : !q.data?.items.length ? (
          <p style={{ color: 'var(--muted)' }}>No incidents match current filters.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>Incident</th>
                <th>Severity</th>
                <th>Status</th>
                <th>Escalation Reason</th>
                <th>Version</th>
                <th>Action</th>
              </tr>
            </thead>
            <tbody>
              {q.data.items.map((inc) => (
                <tr key={inc.incident_id}>
                  <td className="mono">{inc.incident_id.slice(0, 8)}</td>
                  <td>
                    <StatusBadge value={inc.severity} />
                  </td>
                  <td>
                    <StatusBadge value={inc.incident_status} />
                  </td>
                  <td>{inc.escalation_reason}</td>
                  <td>v{inc.version}</td>
                  <td>
                    <Link to={`/incidents/${inc.incident_id}`}>Review Workspace →</Link>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>
    </div>
  )
}
