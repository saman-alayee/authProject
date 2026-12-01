import { useCallback, useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { SiteShell } from '../components/SiteShell'
import { Toast, type ToastState } from '../components/ui/Toast'
import { useAuth } from '../context/AuthContext'

type LocationState = {
  authToast?: string
}

export function HomePage() {
  const navigate = useNavigate()
  const location = useLocation()
  const { status } = useAuth()
  const [toast, setToast] = useState<ToastState | null>(null)
  const toastIdRef = useRef(0)
  const consumedToastKeyRef = useRef<string | null>(null)

  const dismissToast = useCallback(() => {
    setToast(null)
  }, [])

  useEffect(() => {
    const state = (location.state as LocationState | null) ?? null
    const message = state?.authToast?.trim()
    if (!message) return

    const key = `${location.key}:${message}`
    if (consumedToastKeyRef.current === key) return
    consumedToastKeyRef.current = key

    toastIdRef.current += 1
    setToast({ id: toastIdRef.current, message, tone: 'success' })
    navigate('.', { replace: true, state: {} })
  }, [location.key, location.state, navigate])

  return (
    <SiteShell
      onOpenAuth={() => {
        if (status === 'authenticated') return
        navigate('/authentication')
      }}
      onOpenSettings={() => navigate('/settings')}
    >
      <Toast toast={toast} onClose={dismissToast} durationMs={20_000} />
    </SiteShell>
  )
}
