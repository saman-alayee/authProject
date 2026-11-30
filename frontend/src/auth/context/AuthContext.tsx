import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'
import { createAuthConfig, type AuthConfig } from '../config'
import { createAuthApi, type ApiUser, type AuthApi, AuthApiError } from '../services/api'

type AuthStatus = 'loading' | 'authenticated' | 'anonymous'

type AuthContextValue = {
  config: AuthConfig
  api: AuthApi
  user: ApiUser | null
  status: AuthStatus
  refresh: () => Promise<void>
  setUser: (user: ApiUser | null) => void
  logout: () => Promise<void>
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({
  children,
  config: configOverride,
}: {
  children: ReactNode
  config?: ReturnType<typeof createAuthConfig>
}) {
  const config = useMemo(() => configOverride ?? createAuthConfig(), [configOverride])
  const api = useMemo(() => createAuthApi(config), [config])
  const [user, setUser] = useState<ApiUser | null>(null)
  const [status, setStatus] = useState<AuthStatus>('loading')

  const refresh = useCallback(async () => {
    try {
      await api.ensureCsrf()
      const res = await api.me()
      setUser(res.data.user)
      setStatus('authenticated')
    } catch (err) {
      if (err instanceof AuthApiError && (err.status === 401 || err.status === 403)) {
        setUser(null)
        setStatus('anonymous')
        return
      }
      setUser(null)
      setStatus('anonymous')
    }
  }, [api])

  const applyUser = useCallback((next: ApiUser | null) => {
    setUser(next)
    setStatus(next ? 'authenticated' : 'anonymous')
  }, [])

  const logout = useCallback(async () => {
    try {
      await api.logout()
    } finally {
      applyUser(null)
    }
  }, [api, applyUser])

  useEffect(() => {
    void refresh()
  }, [refresh])

  const value = useMemo(
    () => ({ config, api, user, status, refresh, setUser: applyUser, logout }),
    [config, api, user, status, refresh, applyUser, logout],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth() {
  const ctx = useContext(AuthContext)
  if (!ctx) throw new Error('useAuth must be used within AuthProvider')
  return ctx
}
