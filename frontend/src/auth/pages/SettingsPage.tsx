import { Navigate, useNavigate } from 'react-router-dom'
import { SettingsForm } from '../components/SettingsForm'
import { SiteShell } from '../components/SiteShell'
import { useAuth } from '../context/AuthContext'

export function SettingsPage() {
  const navigate = useNavigate()
  const { status } = useAuth()

  if (status === 'loading') {
    return (
      <SiteShell
        variant="settings"
        onOpenAuth={() => navigate('/authentication')}
        onOpenSettings={() => undefined}
      >
        <div className="settings-page" />
      </SiteShell>
    )
  }

  if (status !== 'authenticated') {
    return <Navigate to="/authentication" replace />
  }

  return (
    <SiteShell
      variant="settings"
      onOpenAuth={() => navigate('/authentication')}
      onOpenSettings={() => undefined}
    >
      <div className="settings-page">
        <SettingsForm onCancel={() => navigate('/', { replace: true })} />
      </div>
    </SiteShell>
  )
}
