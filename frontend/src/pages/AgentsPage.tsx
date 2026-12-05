import React, { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { sentinelApi } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { StatusBadge } from '../components/StatusBadge'

export function AgentsPage() {
  const { hasAnyRole } = useAuth()
  const qc = useQueryClient()
  const canWrite = hasAnyRole('OrgAdmin', 'PlatformAdmin')

  const agents = useQuery({ queryKey: ['agents'], queryFn: () => sentinelApi.listAgents() })
  const policies = useQuery({ queryKey: ['policies-for-agents'], queryFn: sentinelApi.listPolicies })

  const [extKey, setExtKey] = useState('')
  const [name, setName] = useState('')
  const [domain, setDomain] = useState('lending')
  const [toolsText, setToolsText] = useState('check_balance, waive_late_fee')
  const [selectedPolicies, setSelectedPolicies] = useState<string[]>([])
  const [err, setErr] = useState<string | null>(null)

  const createMut = useMutation({
    mutationFn: () =>
      sentinelApi.createAgent({
        external_agent_key: extKey,
        name,
        domain,
        assigned_policy_ids: selectedPolicies,
        allowed_tool_catalog: toolsText
          .split(',')
          .map((t) => t.trim())
          .filter(Boolean),
      }),
    onSuccess: () => {
      setExtKey('')
      setName('')
      setErr(null)
      qc.invalidateQueries({ queryKey: ['agents'] })
    },
    onError: (e: Error) => setErr(e.message),
  })

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    createMut.mutate()
  }

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Voice Agent Registry</h1>
      {err && <div className="alert alert-error">{err}</div>}
      <div className="card">
        <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>Monitored Voice Agents</h2>
        {agents.isLoading ? (
          <p>Loading agents...</p>
        ) : !agents.data?.items.length ? (
          <p style={{ color: 'var(--muted)' }}>Register your first Voice Agent to start auditing.</p>
        ) : (
          <table>
            <thead>
              <tr>
                <th>External Agent Key</th>
                <th>Name</th>
                <th>Domain</th>
                <th>Tool Allowlist</th>
                <th>Policies</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              {agents.data.items.map((a) => (
                <tr key={a.voice_agent_id}>
                  <td className="mono">{a.external_agent_key}</td>
                  <td>{a.name}</td>
                  <td>{a.domain}</td>
                  <td className="mono">{(a.allowed_tool_catalog || []).join(', ') || 'Default'}</td>
                  <td>{a.assigned_policy_ids.length || 'Domain default'}</td>
                  <td>
                    <StatusBadge value={a.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </div>

      {canWrite && (
        <div className="card">
          <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>Register Voice Agent</h2>
          <form onSubmit={handleSubmit} className="form-grid" style={{ maxWidth: 540 }}>
            <label>
              External Agent Key
              <input value={extKey} onChange={(e) => setExtKey(e.target.value)} required />
            </label>
            <label>
              Display Name
              <input value={name} onChange={(e) => setName(e.target.value)} required />
            </label>
            <label>
              Domain
              <select value={domain} onChange={(e) => setDomain(e.target.value)}>
                <option value="lending">lending</option>
                <option value="collections">collections</option>
                <option value="banking">banking</option>
                <option value="fintech">fintech</option>
              </select>
            </label>
            <label>
              Allowed Tool Catalog (comma-separated)
              <input value={toolsText} onChange={(e) => setToolsText(e.target.value)} />
            </label>
            {policies.data?.items.length ? (
              <div>
                <div style={{ marginBottom: '0.35rem', fontSize: '0.85rem' }}>
                  Direct Policy Assignments (optional)
                </div>
                {policies.data.items.map((p) => (
                  <label
                    key={p.policy_id}
                    style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: 4 }}
                  >
                    <input
                      type="checkbox"
                      style={{ width: 'auto' }}
                      checked={selectedPolicies.includes(p.policy_id)}
                      onChange={(e) =>
                        setSelectedPolicies((prev) =>
                          e.target.checked
                            ? [...prev, p.policy_id]
                            : prev.filter((id) => id !== p.policy_id),
                        )
                      }
                    />
                    <span>
                      {p.policy_code} — {p.name}
                    </span>
                  </label>
                ))}
              </div>
            ) : null}
            <button type="submit" disabled={createMut.isPending}>
              Register Voice Agent
            </button>
          </form>
        </div>
      )}
    </div>
  )
}
