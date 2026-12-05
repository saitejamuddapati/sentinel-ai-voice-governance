import React from 'react'
import { NavLink } from 'react-router-dom'
import {
  Activity,
  Bot,
  FileSearch,
  KeyRound,
  LayoutDashboard,
  ShieldAlert,
  ShieldCheck,
  Users,
} from 'lucide-react'
import { useAuth } from '../auth/AuthContext'

export function Layout({ children }: { children: React.ReactNode }) {
  const { session, logout, hasAnyRole } = useAuth()
  const canReadGovernance = hasAnyRole(
    'PlatformAdmin',
    'OrgAdmin',
    'ComplianceAdmin',
    'SafetyReviewer',
    'Auditor',
  )
  const canManageAdmin = hasAnyRole('PlatformAdmin', 'OrgAdmin')
  const canManageIntegrations = hasAnyRole('PlatformAdmin', 'OrgAdmin', 'IntegrationDev', 'Auditor')

  return (
    <div className="layout-shell">
      <aside className="sidebar">
        <div className="brand">SENTINEL</div>
        <div style={{ fontSize: '0.78rem', color: 'var(--muted)', marginBottom: '0.5rem' }}>
          <div>{session?.tenantSlug}</div>
          <div className="mono">{session?.email}</div>
          <div>{session?.roles.join(', ')}</div>
        </div>

        {canReadGovernance && (
          <>
            <NavLink to="/overview" className="nav-link">
              <LayoutDashboard size={16} /> Overview
            </NavLink>
            <NavLink to="/calls" className="nav-link">
              <FileSearch size={16} /> Calls Explorer
            </NavLink>
            <NavLink to="/incidents" className="nav-link">
              <ShieldAlert size={16} /> Incidents
            </NavLink>
            <NavLink to="/policies" className="nav-link">
              <ShieldCheck size={16} /> Policies
            </NavLink>
            <NavLink to="/performance" className="nav-link">
              <Activity size={16} /> Performance
            </NavLink>
          </>
        )}

        <NavLink to="/agents" className="nav-link">
          <Bot size={16} /> Voice Agents
        </NavLink>

        {canManageIntegrations && (
          <NavLink to="/integrations" className="nav-link">
            <KeyRound size={16} /> Integrations & Keys
          </NavLink>
        )}

        {canManageAdmin && (
          <NavLink to="/users" className="nav-link">
            <Users size={16} /> Users & Roles
          </NavLink>
        )}

        <div style={{ marginTop: 'auto' }}>
          <button type="button" className="secondary" style={{ width: '100%' }} onClick={logout}>
            Sign Out
          </button>
        </div>
      </aside>
      <main className="main-content">{children}</main>
    </div>
  )
}
