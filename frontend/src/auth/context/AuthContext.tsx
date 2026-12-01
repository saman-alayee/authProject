import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useRef,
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

const AUTH_SYNC_STORAGE_KEY = 'auth:session-sync'
const AUTH_SYNC_CHANNEL = 'auth-session'
export const AUTH_WELCOME_FLAG = 'auth:just-logged-in'

function notifyOtherTabs() {
  try {
    localStorage.setItem(AUTH_SYNC_STORAGE_KEY, String(Date.now()))
  } catch {
    // ignore quota / private mode
  }
  try {
    const bc = new BroadcastChannel(AUTH_SYNC_CHANNEL)
    bc.postMessage({ type: 'auth-changed' })
    bc.close()
  } catch {
    // BroadcastChannel unsupported
  }
}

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
  const refreshInFlightRef = useRef<Promise<void> | null>(null)

  const refresh = useCallback(async () => {
    if (refreshInFlightRef.current) {
      await refreshInFlightRef.current
      return
    }

    const run = (async () => {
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
      } finally {
        refreshInFlightRef.current = null
      }
    })()

    refreshInFlightRef.current = run
    await run
  }, [api])

  const applyUser = useCallback((next: ApiUser | null) => {
    setUser(next)
    setStatus(next ? 'authenticated' : 'anonymous')
    notifyOtherTabs()
  }, [])

  const logout = useCallback(async () => {
    try {
      await api.logout()
    } finally {
      try {
        sessionStorage.removeItem(AUTH_WELCOME_FLAG)
      } catch {
        // ignore
      }
      applyUser(null)
    }
  }, [api, applyUser])

  useEffect(() => {
    void refresh()
  }, [refresh])

  // Keep all tabs in the same browser aligned with the shared session cookie.
  useEffect(() => {
    function syncFromOtherTab() {
      void refresh()
    }

    function onStorage(event: StorageEvent) {
      if (event.key !== AUTH_SYNC_STORAGE_KEY) return
      syncFromOtherTab()
    }

    function onVisibility() {
      if (document.visibilityState === 'visible') syncFromOtherTab()
    }

    window.addEventListener('storage', onStorage)
    document.addEventListener('visibilitychange', onVisibility)
    window.addEventListener('focus', onVisibility)

    let channel: BroadcastChannel | null = null
    try {
      channel = new BroadcastChannel(AUTH_SYNC_CHANNEL)
      channel.onmessage = () => syncFromOtherTab()
    } catch {
      channel = null
    }

    return () => {
      window.removeEventListener('storage', onStorage)
      document.removeEventListener('visibilitychange', onVisibility)
      window.removeEventListener('focus', onVisibility)
      channel?.close()
    }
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
