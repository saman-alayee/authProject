import { useLayoutEffect } from 'react'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { AuthProvider, createAuthConfig } from './auth'
import { AuthenticationPage } from './auth/pages/AuthenticationPage'
import { HomePage } from './auth/pages/HomePage'
import { SettingsPage } from './auth/pages/SettingsPage'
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
      <BrowserRouter>
        <Routes>
          <Route path="/" element={<HomePage />} />
          <Route path="/authentication" element={<AuthenticationPage />} />
          <Route path="/settings" element={<SettingsPage />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </BrowserRouter>
    </AuthProvider>
  )
}
