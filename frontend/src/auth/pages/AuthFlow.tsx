import { useCallback, useEffect, useRef, useState } from 'react'
import { AuthModal } from '../components/AuthModal'
import { SiteShell } from '../components/SiteShell'
import { Toast, type ToastState } from '../components/ui/Toast'
import { useAuth } from '../context/AuthContext'
import { useAuthFlow } from '../hooks/useAuthFlow'

export function AuthFlow() {
  const { status, user } = useAuth()
  const [authOpen, setAuthOpen] = useState(false)
  const [toast, setToast] = useState<ToastState | null>(null)
  const needsProfile = Boolean(user && !user.profileCompleted)
  const flow = useAuthFlow(authOpen || needsProfile)
  const sessionIntentRef = useRef(false)
  const toastIdRef = useRef(0)

  const showToast = useCallback((message: string, tone: ToastState['tone'] = 'success') => {
    toastIdRef.current += 1
    setToast({ id: toastIdRef.current, message, tone })
  }, [])

  useEffect(() => {
    if (authOpen || needsProfile) {
      sessionIntentRef.current = true
    }
  }, [authOpen, needsProfile])

  useEffect(() => {
    if (needsProfile) {
      setAuthOpen(true)
      return
    }
    if (status === 'authenticated' && user?.profileCompleted) {
      if (sessionIntentRef.current) {
        sessionIntentRef.current = false
        const name = user.fullName?.trim()
        showToast(name ? `${name} عزیز، ورود شما موفق بود.` : 'ورود شما با موفقیت انجام شد.')
      }
      setAuthOpen(false)
    }
  }, [status, user, needsProfile, showToast])

  const modalOpen = authOpen || needsProfile

  return (
    <SiteShell authOpen={modalOpen} onOpenAuth={() => setAuthOpen(true)}>
      <AuthModal
        open={modalOpen}
        onClose={() => {
          if (needsProfile) return
          setAuthOpen(false)
        }}
        flow={flow}
      />
      <Toast toast={toast} onClose={() => setToast(null)} />
    </SiteShell>
  )
}
