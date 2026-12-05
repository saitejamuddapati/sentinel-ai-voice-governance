import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ApiError, sentinelApi } from '../api/client'
import { useAuth } from '../auth/AuthContext'

export function LoginPage() {
  const { loginWithToken } = useAuth()
  const navigate = useNavigate()
  const [tenantSlug, setTenantSlug] = useState('yubi-demo')
  const [email, setEmail] = useState('admin@yubi-demo.invalid')
  const [password, setPassword] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    setLoading(true)
    try {
      const resp = await sentinelApi.login({ tenant_slug: tenantSlug, email, password })
      loginWithToken(resp, tenantSlug, email)
      if (resp.roles.includes('IntegrationDev') && resp.roles.length === 1) {
        navigate('/integrations')
      } else {
        navigate('/overview')
      }
    } catch (err) {
      if (err instanceof ApiError) {
        if (err.status === 429) {
          setError('Too many failed sign-in attempts (429). Please wait 60 seconds before retrying.')
        } else {
          setError(`${err.status}: ${err.message}`)
        }
      } else {
        setError('Unable to reach SENTINEL API.')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ maxWidth: 420, margin: '6rem auto', padding: '1rem' }}>
      <div className="card">
        <h1 style={{ marginTop: 0, fontSize: '1.35rem', color: 'var(--accent)' }}>
          SENTINEL Governance Sign In
        </h1>
        <p style={{ color: 'var(--muted)', fontSize: '0.88rem' }}>
          Tenant-scoped authentication for AI voice safety & compliance auditing.
        </p>
        {error && <div className="alert alert-error">{error}</div>}
        <form onSubmit={onSubmit} className="form-grid">
          <label>
            Tenant Slug
            <input
              value={tenantSlug}
              onChange={(e) => setTenantSlug(e.target.value)}
              required
              placeholder="yubi-demo"
            />
          </label>
          <label>
            Email
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              required
              placeholder="admin@yubi-demo.invalid"
            />
          </label>
          <label>
            Password
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              required
            />
          </label>
          <button type="submit" disabled={loading}>
            {loading ? 'Signing in...' : 'Sign In'}
          </button>
        </form>
      </div>
    </div>
  )
}
