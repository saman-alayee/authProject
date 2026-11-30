import { useEffect, useState } from 'react'
import { AuthModal } from '../components/AuthModal'
import { SiteShell } from '../components/SiteShell'
import { useAuth } from '../context/AuthContext'
import { useAuthFlow } from '../hooks/useAuthFlow'

export function AuthFlow() {
  const { status, user } = useAuth()
  const [authOpen, setAuthOpen] = useState(false)
  const needsProfile = Boolean(user && !user.profileCompleted)
  const flow = useAuthFlow(authOpen || needsProfile)

  useEffect(() => {
    if (needsProfile) {
      setAuthOpen(true)
      return
    }
    if (status === 'authenticated' && user?.profileCompleted) {
      setAuthOpen(false)
    }
  }, [status, user, needsProfile])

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
    </SiteShell>
  )
}
