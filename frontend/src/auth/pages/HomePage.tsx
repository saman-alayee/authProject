import { useEffect, useRef, useState } from 'react'
import { useLocation, useNavigate } from 'react-router-dom'
import { SettingsModal } from '../components/SettingsModal'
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
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [toast, setToast] = useState<ToastState | null>(null)
  const toastIdRef = useRef(0)

  useEffect(() => {
    const state = location.state as LocationState | null
    if (!state?.authToast) return
    toastIdRef.current += 1
    setToast({ id: toastIdRef.current, message: state.authToast, tone: 'success' })
    navigate('.', { replace: true, state: null })
  }, [location.state, navigate])

  return (
    <SiteShell
      onOpenAuth={() => {
        if (status === 'authenticated') return
        navigate('/authentication')
      }}
      onOpenSettings={() => setSettingsOpen(true)}
    >
      <SettingsModal open={settingsOpen} onClose={() => setSettingsOpen(false)} />
      <Toast toast={toast} onClose={() => setToast(null)} />
    </SiteShell>
  )
}
