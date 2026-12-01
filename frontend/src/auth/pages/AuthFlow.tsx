import { useCallback, useEffect, useRef, useState } from 'react'
import { AuthModal } from '../components/AuthModal'
import { SettingsModal } from '../components/SettingsModal'
import { SiteShell } from '../components/SiteShell'
import { Toast, type ToastState } from '../components/ui/Toast'
import { useAuth } from '../context/AuthContext'
import { useAuthFlow } from '../hooks/useAuthFlow'

export function AuthFlow() {
  const { status, user } = useAuth()
  const [authOpen, setAuthOpen] = useState(false)
  const [settingsOpen, setSettingsOpen] = useState(false)
  const [toast, setToast] = useState<ToastState | null>(null)
  const flow = useAuthFlow(authOpen)
  const sessionIntentRef = useRef(false)
  const toastIdRef = useRef(0)

  const showToast = useCallback((message: string, tone: ToastState['tone'] = 'success') => {
    toastIdRef.current += 1
    setToast({ id: toastIdRef.current, message, tone })
  }, [])

  useEffect(() => {
    if (authOpen) {
      sessionIntentRef.current = true
    }
  }, [authOpen])

  useEffect(() => {
    if (status === 'authenticated' && user) {
      if (sessionIntentRef.current) {
        sessionIntentRef.current = false
        const name = user.fullName?.trim()
        showToast(name ? `${name} عزیز، ورود شما موفق بود.` : 'ورود / ثبت‌نام با موفقیت انجام شد.')
      }
      setAuthOpen(false)
    }
  }, [status, user, showToast])

  return (
    <SiteShell
      authOpen={authOpen}
      onOpenAuth={() => setAuthOpen(true)}
      onOpenSettings={() => setSettingsOpen(true)}
    >
      <AuthModal open={authOpen} onClose={() => setAuthOpen(false)} flow={flow} />
      <SettingsModal open={settingsOpen} onClose={() => setSettingsOpen(false)} />
      <Toast toast={toast} onClose={() => setToast(null)} />
    </SiteShell>
  )
}
