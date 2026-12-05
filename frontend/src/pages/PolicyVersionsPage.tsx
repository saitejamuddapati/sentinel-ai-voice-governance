import { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { sentinelApi } from '../api/client'
import { useAuth } from '../auth/AuthContext'
import { StatusBadge } from '../components/StatusBadge'

export function PolicyVersionsPage() {
  const { policyId = '' } = useParams()
  const { hasAnyRole } = useAuth()
  const qc = useQueryClient()
  const canManage = hasAnyRole('ComplianceAdmin', 'PlatformAdmin')
  const [rationale, setRationale] = useState('Validated and approved for production enforcement')
  const [err, setErr] = useState<string | null>(null)

  const q = useQuery({
    queryKey: ['policy-versions', policyId],
    queryFn: () => sentinelApi.listPolicyVersions(policyId),
  })

  const transitionMut = useMutation({
    mutationFn: ({ id, target }: { id: string; target: string }) =>
      sentinelApi.transitionPolicyVersion(id, { target_status: target, rationale }),
    onSuccess: () => {
      setErr(null)
      qc.invalidateQueries({ queryKey: ['policy-versions', policyId] })
    },
    onError: (e: Error) => setErr(e.message),
  })

  return (
    <div>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
        <h1 style={{ marginTop: 0 }}>Immutable Policy Version History</h1>
        <Link to="/policies">← Back to Policies</Link>
      </div>
      {err && <div className="alert alert-error">{err}</div>}

      {canManage && (
        <div className="card">
          <label>
            Lifecycle Change Rationale
            <input value={rationale} onChange={(e) => setRationale(e.target.value)} />
          </label>
        </div>
      )}

      {(q.data?.items || []).map((v) => (
        <div key={v.policy_version_id} className="card">
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <div>
              <strong className="mono">
                {v.policy_code} v{v.version_number}
              </strong>{' '}
              <StatusBadge value={v.lifecycle_status} />{' '}
              <StatusBadge value={v.severity_default} />
            </div>
            {canManage && (
              <div style={{ display: 'flex', gap: '0.5rem' }}>
                {v.lifecycle_status === 'DRAFT' && (
                  <button
                    type="button"
                    onClick={() =>
                      transitionMut.mutate({ id: v.policy_version_id, target: 'VALIDATED' })
                    }
                  >
                    Validate
                  </button>
                )}
                {v.lifecycle_status === 'VALIDATED' && (
                  <button
                    type="button"
                    onClick={() =>
                      transitionMut.mutate({ id: v.policy_version_id, target: 'ACTIVE' })
                    }
                  >
                    Activate
                  </button>
                )}
                {v.lifecycle_status === 'ACTIVE' && (
                  <button
                    type="button"
                    className="secondary"
                    onClick={() =>
                      transitionMut.mutate({ id: v.policy_version_id, target: 'DEPRECATED' })
                    }
                  >
                    Deprecate
                  </button>
                )}
              </div>
            )}
          </div>
          <div className="mono" style={{ color: 'var(--muted)', marginTop: 6 }}>
            content_hash: {v.content_hash} | provenance: {v.minimum_provenance_policy} | evidence:{' '}
            {v.required_evidence_types.join(', ')}
          </div>
          <pre
            className="mono"
            style={{
              background: 'var(--bg)',
              padding: '0.75rem',
              borderRadius: 6,
              overflowX: 'auto',
            }}
          >
            {JSON.stringify(v.deterministic_rules, null, 2)}
          </pre>
        </div>
      ))}
    </div>
  )
}
