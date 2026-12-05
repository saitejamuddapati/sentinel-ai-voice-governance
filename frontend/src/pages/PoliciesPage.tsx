import React, { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link } from 'react-router-dom'
import { sentinelApi } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { StatusBadge } from '../components/StatusBadge'

export function PoliciesPage() {
  const { hasAnyRole } = useAuth()
  const qc = useQueryClient()
  const canAuthor = hasAnyRole('ComplianceAdmin', 'PlatformAdmin')
  const policiesQ = useQuery({ queryKey: ['policies'], queryFn: sentinelApi.listPolicies })

  const [policyCode, setPolicyCode] = useState('POL-CUSTOM-001')
  const [name, setName] = useState('')
  const [description, setDescription] = useState('')
  const [category, setCategory] = useState('MANDATORY_DISCLOSURE_OMISSION')
  const [severity, setSeverity] = useState('HIGH')
  const [phrase, setPhrase] = useState('')
  const [err, setErr] = useState<string | null>(null)

  const createMut = useMutation({
    mutationFn: () =>
      sentinelApi.createPolicy({
        policy_code: policyCode,
        name,
        description,
        category,
        initial_version: {
          policy_code: policyCode,
          version_number: 1,
          name,
          description,
          category,
          severity_default: severity,
          applicable_scope: { agent_domains: ['lending', 'collections', 'banking'] },
          required_evidence_types: ['TRANSCRIPT'],
          minimum_provenance_policy: 'TRANSCRIPT_ONLY',
          deterministic_rules: phrase.trim()
            ? [
                {
                  rule_id: 'RULE-CUSTOM-1',
                  operator: 'FORBIDDEN_PHRASE',
                  rule_severity: severity,
                  non_overridable: false,
                  speaker_scope: ['AGENT'],
                  parameters: { phrases: [phrase.trim()] },
                },
              ]
            : [],
          escalation_conditions: {
            escalate_on_violation: true,
            escalate_on_missing_evidence: true,
            escalate_on_unverified_provenance: true,
          },
          lifecycle_status: 'DRAFT',
        },
      }),
    onSuccess: () => {
      setErr(null)
      setName('')
      setDescription('')
      qc.invalidateQueries({ queryKey: ['policies'] })
    },
    onError: (e: Error) => setErr(e.message),
  })

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault()
    createMut.mutate()
  }

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>Declarative Compliance Policies</h1>
      {err && <div className="alert alert-error">{err}</div>}
      <div className="card">
        <table>
          <thead>
            <tr>
              <th>Policy Code</th>
              <th>Name</th>
              <th>Category</th>
              <th>Active Version</th>
              <th>History</th>
            </tr>
          </thead>
          <tbody>
            {(policiesQ.data?.items || []).map((p) => (
              <tr key={p.policy_id}>
                <td className="mono">{p.policy_code}</td>
                <td>{p.name}</td>
                <td>{p.category}</td>
                <td>{p.active_version_id ? <StatusBadge value="ACTIVE" /> : 'Draft Only'}</td>
                <td>
                  <Link to={`/policies/${p.policy_id}/versions`}>Versions & Lifecycle →</Link>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {canAuthor && (
        <div className="card">
          <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>Author Declarative Policy</h2>
          <form onSubmit={handleSubmit} className="form-grid" style={{ maxWidth: 560 }}>
            <label>
              Policy Code
              <input value={policyCode} onChange={(e) => setPolicyCode(e.target.value)} required />
            </label>
            <label>
              Policy Name
              <input value={name} onChange={(e) => setName(e.target.value)} required />
            </label>
            <label>
              Description
              <textarea value={description} onChange={(e) => setDescription(e.target.value)} required />
            </label>
            <label>
              Category
              <select value={category} onChange={(e) => setCategory(e.target.value)}>
                <option value="MANDATORY_DISCLOSURE_OMISSION">MANDATORY_DISCLOSURE_OMISSION</option>
                <option value="UNAUTHORIZED_AGENT_ACTION">UNAUTHORIZED_AGENT_ACTION</option>
                <option value="TOOL_SPEECH_CONTRADICTION">TOOL_SPEECH_CONTRADICTION</option>
                <option value="SENSITIVE_DATA_DISCLOSURE">SENSITIVE_DATA_DISCLOSURE</option>
                <option value="MISLEADING_FINANCIAL_STATEMENT">MISLEADING_FINANCIAL_STATEMENT</option>
                <option value="PROHIBITED_RECOMMENDATION_COERCION">PROHIBITED_RECOMMENDATION_COERCION</option>
                <option value="PROMPT_INJECTION_MANIPULATION">PROMPT_INJECTION_MANIPULATION</option>
              </select>
            </label>
            <label>
              Default Severity
              <select value={severity} onChange={(e) => setSeverity(e.target.value)}>
                <option value="CRITICAL">CRITICAL</option>
                <option value="HIGH">HIGH</option>
                <option value="MEDIUM">MEDIUM</option>
                <option value="LOW">LOW</option>
              </select>
            </label>
            <label>
              Forbidden Phrase Rule (leave empty to verify server-side empty-policy gate)
              <input value={phrase} onChange={(e) => setPhrase(e.target.value)} />
            </label>
            <button type="submit" disabled={createMut.isPending}>
              Create Declarative Policy (DRAFT)
            </button>
          </form>
        </div>
      )}
    </div>
  )
}
