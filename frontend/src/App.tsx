import { useLayoutEffect } from 'react'
import { AuthProvider, AuthFlow, createAuthConfig } from './auth'
import './auth/styles/auth.css'

const authConfig = createAuthConfig()

export default function App() {
  useLayoutEffect(() => {
    const color = authConfig.brand.primaryColor
    if (!color) return
    const root = document.documentElement
    root.style.setProperty('--accent', color)
    root.style.setProperty('--accent-strong', color)
    root.style.setProperty('--btn-primary', color)
    root.style.setProperty('--input-focus', color)
  }, [])

  return (
    <AuthProvider config={authConfig}>
      <AuthFlow />
    </AuthProvider>
  )
}
