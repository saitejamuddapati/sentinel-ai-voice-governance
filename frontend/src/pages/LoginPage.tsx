import React, { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { ApiError, sentinelApi } from '../api/client'
import { useAuth } from '../auth/AuthContext'

const DEMO_ROLE_ACCOUNTS = [
  {
    email: 'admin@yubi-demo.invalid',
    roles: 'PlatformAdmin, OrgAdmin, ComplianceAdmin, SafetyReviewer',
    purpose: 'Full demo access: dashboard, incidents, policies, agents, keys, and users',
  },
  {
    email: 'compliance@yubi-demo.invalid',
    roles: 'ComplianceAdmin',
    purpose: 'Author, validate, activate, and deprecate declarative safety policies',
  },
  {
    email: 'reviewer@yubi-demo.invalid',
    roles: 'SafetyReviewer',
    purpose: 'Triage incident queue and submit human review verdicts with audit rationale',
  },
  {
    email: 'auditor@yubi-demo.invalid',
    roles: 'Auditor',
    purpose: 'Read-only compliance inspection & Auditor Cryptographic Integrity Reports',
  },
  {
    email: 'integration@yubi-demo.invalid',
    roles: 'IntegrationDev',
    purpose: 'Register Ed25519 signing keys and connect voice / STT ingestion pipelines',
  },
]

const AUTHORITY_PROFILES = [
  {
    value: 'WORKSPACE_OWNER',
    label: 'Full Workspace Owner (Recommended)',
    summary:
      'Grants all 6 operational roles inside your new workspace: upload JSON calls, connect Voice Agents & STT APIs, manage policies, review incidents, and invite teammates.',
  },
  {
    value: 'COMPLIANCE_LEAD',
    label: 'Compliance & Safety Lead',
    summary:
      'Grants OrgAdmin, ComplianceAdmin, SafetyReviewer, and Auditor inside your new workspace: author policies, upload test calls, and triage incidents.',
  },
  {
    value: 'INTEGRATION_ENGINEER',
    label: 'Integration & Voice Pipeline Engineer',
    summary:
      'Grants OrgAdmin, IntegrationDev, and Auditor inside your new workspace: upload JSON batches, generate API keys, register Ed25519 keys, and connect STT pipelines.',
  },
]

export function LoginPage() {
  const { loginWithToken } = useAuth()
  const navigate = useNavigate()

  const [mode, setMode] = useState<'login' | 'register'>('login')
  const [tenantSlug, setTenantSlug] = useState('yubi-demo')
  const [email, setEmail] = useState('admin@yubi-demo.invalid')
  const [password, setPassword] = useState('')

  const [orgName, setOrgName] = useState('')
  const [newSlug, setNewSlug] = useState('')
  const [newEmail, setNewEmail] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [authorityProfile, setAuthorityProfile] = useState('WORKSPACE_OWNER')
  const [seedDefaults, setSeedDefaults] = useState(true)

  const [error, setError] = useState<string | null>(null)
  const [loading, setLoading] = useState(false)

  async function onSubmitLogin(e: React.FormEvent) {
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

  async function onSubmitRegister(e: React.FormEvent) {
    e.preventDefault()
    setError(null)
    setLoading(true)
    const slugNormalized = newSlug.trim().toLowerCase()
    try {
      const resp = await sentinelApi.registerWorkspace({
        organization_name: orgName.trim(),
        tenant_slug: slugNormalized,
        email: newEmail.trim(),
        password: newPassword,
        authority_profile: authorityProfile,
        seed_defaults: seedDefaults,
      })
      loginWithToken(resp, slugNormalized, newEmail.trim().toLowerCase())
      navigate('/overview')
    } catch (err) {
      if (err instanceof ApiError) {
        setError(`${err.status}: ${err.message}`)
      } else {
        setError('Unable to reach SENTINEL API.')
      }
    } finally {
      setLoading(false)
    }
  }

  return (
    <div style={{ maxWidth: 820, margin: '3rem auto', padding: '1rem' }}>
      <div className="card">
        <h1 style={{ marginTop: 0, fontSize: '1.35rem', color: 'var(--accent)' }}>
          SENTINEL Governance Sign In
        </h1>
        <p style={{ color: 'var(--muted)', fontSize: '0.88rem' }}>
          Sign in to evaluate the pre-seeded <span className="mono">yubi-demo</span> tenant or create
          your own isolated workspace to upload call transcripts and connect Voice / STT agents.
        </p>

        <div style={{ display: 'flex', gap: '0.5rem', marginBottom: '1rem' }}>
          <button
            type="button"
            className={mode === 'login' ? '' : 'secondary'}
            onClick={() => {
              setError(null)
              setMode('login')
            }}
          >
            Sign In (Evaluation / Existing Org)
          </button>
          <button
            type="button"
            className={mode === 'register' ? '' : 'secondary'}
            onClick={() => {
              setError(null)
              setMode('register')
            }}
          >
            Create Isolated Workspace
          </button>
        </div>

        {error && <div className="alert alert-error">{error}</div>}

        {mode === 'login' ? (
          <form onSubmit={onSubmitLogin} className="form-grid" style={{ maxWidth: 460 }}>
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
        ) : (
          <form onSubmit={onSubmitRegister} className="form-grid" style={{ maxWidth: 540 }}>
            <label>
              Organization / Company Name
              <input
                value={orgName}
                onChange={(e) => {
                  const val = e.target.value
                  setOrgName(val)
                  if (!newSlug) {
                    setNewSlug(
                      val
                        .toLowerCase()
                        .replace(/[^a-z0-9]+/g, '-')
                        .replace(/^-|-$/g, '')
                        .slice(0, 48),
                    )
                  }
                }}
                required
                minLength={2}
                placeholder="Acme Lending AI Team"
              />
            </label>
            <label>
              Workspace Slug (lowercase, digits, hyphens)
              <input
                value={newSlug}
                onChange={(e) => setNewSlug(e.target.value.toLowerCase())}
                required
                pattern="^[a-z0-9-]+$"
                minLength={2}
                maxLength={64}
                placeholder="acme-lending-eval"
              />
            </label>
            <label>
              Your Work Email
              <input
                type="email"
                value={newEmail}
                onChange={(e) => setNewEmail(e.target.value)}
                required
                placeholder="you@company.com"
              />
            </label>
            <label>
              Password (min 8 characters)
              <input
                type="password"
                value={newPassword}
                onChange={(e) => setNewPassword(e.target.value)}
                required
                minLength={8}
              />
            </label>
            <label>
              Authority Profile Inside Your New Workspace
              <select
                value={authorityProfile}
                onChange={(e) => setAuthorityProfile(e.target.value)}
              >
                {AUTHORITY_PROFILES.map((p) => (
                  <option key={p.value} value={p.value}>
                    {p.label}
                  </option>
                ))}
              </select>
            </label>
            <div style={{ fontSize: '0.82rem', color: 'var(--muted)' }}>
              {AUTHORITY_PROFILES.find((p) => p.value === authorityProfile)?.summary}
            </div>
            <label style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <input
                type="checkbox"
                style={{ width: 'auto' }}
                checked={seedDefaults}
                onChange={(e) => setSeedDefaults(e.target.checked)}
              />
              <span>
                Pre-load 10 starter financial compliance policies & sample Voice Agents
              </span>
            </label>
            <button type="submit" disabled={loading}>
              {loading ? 'Creating Workspace...' : 'Create Workspace & Sign In'}
            </button>
          </form>
        )}
      </div>

      {mode === 'login' && (
        <div className="card">
          <h2 style={{ marginTop: 0, fontSize: '1.05rem' }}>
            Sample Evaluation Role Accounts (<span className="mono">yubi-demo</span> Guide)
          </h2>
          <p style={{ color: 'var(--muted)', fontSize: '0.85rem', marginTop: 0 }}>
            Use these seeded accounts to test Separation of Duties across the 6 RBAC roles (or click
            Create Isolated Workspace above to launch your own sandbox). Demo password is configured
            in <span className="mono">.env</span> (<span className="mono">SentinelDemoAdmin#2026</span>
            ).
          </p>
          <table>
            <thead>
              <tr>
                <th>Sample Email</th>
                <th>Assigned Authority</th>
                <th>What This Role Evaluates</th>
                <th>Quick Fill</th>
              </tr>
            </thead>
            <tbody>
              {DEMO_ROLE_ACCOUNTS.map((acc) => (
                <tr key={acc.email}>
                  <td className="mono">{acc.email}</td>
                  <td>{acc.roles}</td>
                  <td>{acc.purpose}</td>
                  <td>
                    <button
                      type="button"
                      className="secondary"
                      onClick={() => {
                        setTenantSlug('yubi-demo')
                        setEmail(acc.email)
                      }}
                    >
                      Use Email
                    </button>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  )
}
