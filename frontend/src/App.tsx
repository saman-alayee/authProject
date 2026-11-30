import { AuthProvider, AuthFlow } from './auth'
import { createAuthConfig } from './auth/config'
import './auth/styles/auth.css'

const authConfig = createAuthConfig()

export default function App() {
  return (
    <AuthProvider config={authConfig}>
      <AuthFlow />
    </AuthProvider>
  )
}
