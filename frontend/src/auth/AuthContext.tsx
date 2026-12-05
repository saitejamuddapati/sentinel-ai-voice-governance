import React, { createContext, useContext, useEffect, useState } from 'react'
import { setAuthTokenGetter } from '../api/client'
import type { TokenResponse } from '../types'

interface AuthSession {
  token: string
  tenantId: string
  tenantSlug: string
  email: string
  roles: string[]
}

interface AuthContextValue {
  session: AuthSession | null
  loginWithToken: (resp: TokenResponse, tenantSlug: string, email: string) => void
  logout: () => void
  hasAnyRole: (...roles: string[]) => boolean
}

const STORAGE_KEY = 'sentinel_auth_session_v1'
const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: React.ReactNode }) {
  const [session, setSession] = useState<AuthSession | null>(() => {
    try {
      const raw = sessionStorage.getItem(STORAGE_KEY)
      return raw ? (JSON.parse(raw) as AuthSession) : null
    } catch {
      return null
    }
  })

  useEffect(() => {
    setAuthTokenGetter(() => session?.token ?? null)
  }, [session])

  const loginWithToken = (resp: TokenResponse, tenantSlug: string, email: string) => {
    const next: AuthSession = {
      token: resp.access_token,
      tenantId: resp.tenant_id,
      tenantSlug: resp.tenant_slug || tenantSlug,
      email: resp.email || email,
      roles: resp.roles || [],
    }
    sessionStorage.setItem(STORAGE_KEY, JSON.stringify(next))
    setSession(next)
  }

  const logout = () => {
    sessionStorage.removeItem(STORAGE_KEY)
    setSession(null)
  }

  const hasAnyRole = (...allowed: string[]) => {
    if (!session) return false
    return allowed.some((r) => session.roles.includes(r))
  }

  return (
    <AuthContext.Provider value={{ session, loginWithToken, logout, hasAnyRole }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used inside AuthProvider')
  return ctx
}
