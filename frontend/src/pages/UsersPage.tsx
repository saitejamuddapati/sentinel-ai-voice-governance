import React, { useState } from 'react'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { sentinelApi } from '../api/client'
import { StatusBadge } from '../components/StatusBadge'

const ALL_ROLES = [
  'PlatformAdmin',
  'OrgAdmin',
  'IntegrationDev',
  'ComplianceAdmin',
  'SafetyReviewer',
  'Auditor',
]

export function UsersPage() {
  const qc = useQueryClient()
  const usersQ = useQuery({ queryKey: ['users'], queryFn: sentinelApi.listUsers })

  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [roles, setRoles] = useState<string[]>(['SafetyReviewer'])
  const [err, setErr] = useState<string | null>(null)

  const createMut = useMutation({
    mutationFn: () => sentinelApi.createUser({ email, password, roles }),
    onSuccess: () => {
      setEmail('')
      setPassword('')
      setErr(null)
      qc.invalidateQueries({ queryKey: ['users'] })
    },
    onError: (e: Error) => setErr(e.message),
  })

  const toggleStatusMut = useMutation({
    mutationFn: ({ userId, nextStatus }: { userId: string; nextStatus: string }) =>
      sentinelApi.updateUserRoles(userId, { status: nextStatus }),
    onSuccess: () => {
      setErr(null)
      qc.invalidateQueries({ queryKey: ['users'] })
    },
    onError: (e: Error) => setErr(e.message),
  })

  function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    createMut.mutate()
  }

  return (
    <div>
      <h1 style={{ marginTop: 0 }}>User & Role Management (6-Role RBAC)</h1>
      {err && <div className="alert alert-error">{err}</div>}
      <div className="card">
        <table>
          <thead>
            <tr>
              <th>Email</th>
              <th>Roles</th>
              <th>Status</th>
              <th>Actions</th>
            </tr>
          </thead>
          <tbody>
            {(usersQ.data?.items || []).map((u) => (
              <tr key={u.user_id}>
                <td className="mono">{u.email}</td>
                <td>{u.roles.join(', ')}</td>
                <td>
                  <StatusBadge value={u.status} />
                </td>
                <td>
                  <button
                    type="button"
                    className="secondary"
                    onClick={() =>
                      toggleStatusMut.mutate({
                        userId: u.user_id,
                        nextStatus: u.status === 'ACTIVE' ? 'DISABLED' : 'ACTIVE',
                      })
                    }
                  >
                    {u.status === 'ACTIVE' ? 'Disable' : 'Enable'}
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="card">
        <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>Create Tenant User</h2>
        <form onSubmit={onSubmit} className="form-grid" style={{ maxWidth: 480 }}>
          <label>
            Email
            <input type="email" value={email} onChange={(e) => setEmail(e.target.value)} required />
          </label>
          <label>
            Password (min 8 chars)
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              minLength={8}
              required
            />
          </label>
          <div>
            {ALL_ROLES.map((r) => (
              <label key={r} style={{ display: 'flex', gap: '0.5rem', alignItems: 'center', marginBottom: 4 }}>
                <input
                  type="checkbox"
                  style={{ width: 'auto' }}
                  checked={roles.includes(r)}
                  onChange={(e) =>
                    setRoles((prev) =>
                      e.target.checked ? [...prev, r] : prev.filter((x) => x !== r),
                    )
                  }
                />
                <span>{r}</span>
              </label>
            ))}
          </div>
          <button type="submit" disabled={createMut.isPending}>
            Create User
          </button>
        </form>
      </div>
    </div>
  )
}
