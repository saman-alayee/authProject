import { useEffect, useState } from 'react'
import { AuthModal } from '../components/AuthModal'
import { SiteShell } from '../components/SiteShell'
import { useAuth } from '../context/AuthContext'
import { useAuthFlow } from '../hooks/useAuthFlow'

export function AuthFlow() {
  const { status } = useAuth()
  const [authOpen, setAuthOpen] = useState(false)
  const flow = useAuthFlow(authOpen)

  useEffect(() => {
    if (status === 'authenticated') setAuthOpen(false)
  }, [status])

  return (
    <SiteShell
      authOpen={authOpen && status !== 'authenticated'}
      onOpenAuth={() => setAuthOpen(true)}
    >
      <AuthModal
        open={authOpen && status !== 'authenticated'}
        onClose={() => setAuthOpen(false)}
        flow={flow}
      />
    </SiteShell>
  )
}
