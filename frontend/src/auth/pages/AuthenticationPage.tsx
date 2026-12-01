import { useCallback, useEffect, useRef } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { AuthPanel } from '../components/AuthPanel'
import { SiteShell } from '../components/SiteShell'
import { isAuthStep } from '../flow/steps'
import { useAuth } from '../context/AuthContext'
import { useAuthFlow } from '../hooks/useAuthFlow'
import type { AuthStep } from '../types'

export function AuthenticationPage() {
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const { status, user } = useAuth()
  const applyingHistoryRef = useRef(false)
  const bootstrappedRef = useRef(false)
  const redirectedRef = useRef(false)

  const stepParamRef = useRef(searchParams.get('step'))
  stepParamRef.current = searchParams.get('step')

  const pushStep = useCallback(
    (step: AuthStep) => {
      if (applyingHistoryRef.current) return
      if (stepParamRef.current === step) return
      setSearchParams({ step }, { replace: step === 'phone' && !bootstrappedRef.current })
      bootstrappedRef.current = true
      stepParamRef.current = step
    },
    [setSearchParams],
  )

  const flow = useAuthFlow({
    active: status === 'anonymous',
    onStepChange: pushStep,
  })

  // Browser back/forward → restore matching step.
  useEffect(() => {
    if (status !== 'anonymous') return
    const raw = searchParams.get('step')
    const next = isAuthStep(raw) ? raw : 'phone'
    if (next === flow.step) return
    applyingHistoryRef.current = true
    flow.restoreStep(next)
    applyingHistoryRef.current = false
  }, [searchParams, status]) // eslint-disable-line react-hooks/exhaustive-deps -- sync URL → step only

  useEffect(() => {
    if (status !== 'authenticated' || !user || redirectedRef.current) return
    redirectedRef.current = true
    const name = user.fullName?.trim()
    navigate('/', {
      replace: true,
      state: {
        authToast: name
          ? `${name} عزیز، ورود شما موفق بود.`
          : 'ورود / ثبت‌نام با موفقیت انجام شد.',
      },
    })
  }, [status, user, navigate])

  function exitToHome() {
    navigate('/', { replace: true })
  }

  if (status === 'loading' || status === 'authenticated') {
    return (
      <SiteShell authOpen onOpenAuth={() => undefined} onOpenSettings={() => undefined}>
        <div className="auth-page">
          <div className="auth-page-bg" aria-hidden="true" />
        </div>
      </SiteShell>
    )
  }

  return (
    <SiteShell authOpen onOpenAuth={() => undefined} onOpenSettings={() => undefined}>
      <AuthPanel flow={flow} onExit={exitToHome} />
    </SiteShell>
  )
}
