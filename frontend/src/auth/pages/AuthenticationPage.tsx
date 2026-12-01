import { useCallback, useEffect, useRef } from 'react'
import { useNavigate, useSearchParams } from 'react-router-dom'
import { AuthPanel } from '../components/AuthPanel'
import { SiteShell } from '../components/SiteShell'
import { isAuthStep } from '../flow/steps'
import { AUTH_WELCOME_FLAG, useAuth } from '../context/AuthContext'
import { useAuthFlow } from '../hooks/useAuthFlow'
import type { AuthStep } from '../types'

export function AuthenticationPage() {
  const navigate = useNavigate()
  const [searchParams, setSearchParams] = useSearchParams()
  const { status, user, refresh } = useAuth()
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

  useEffect(() => {
    if (status !== 'anonymous') return
    const raw = searchParams.get('step')
    const next = isAuthStep(raw) ? raw : 'phone'
    if (next === flow.step) return
    applyingHistoryRef.current = true
    flow.restoreStep(next)
    applyingHistoryRef.current = false
  }, [searchParams, status]) // eslint-disable-line react-hooks/exhaustive-deps -- sync URL → step only

  // Already logged-in (same browser session / other tab): show that account, no re-login.
  useEffect(() => {
    if (status !== 'authenticated' || !user || redirectedRef.current) return
    redirectedRef.current = true

    let showWelcome = false
    try {
      showWelcome = sessionStorage.getItem(AUTH_WELCOME_FLAG) === '1'
      if (showWelcome) sessionStorage.removeItem(AUTH_WELCOME_FLAG)
    } catch {
      showWelcome = false
    }

    if (!showWelcome) {
      navigate('/', { replace: true })
      return
    }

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

  // Safety net if a stale tab still submits login/register while a session exists.
  useEffect(() => {
    if (flow.errorCode !== 'ALREADY_AUTHENTICATED') return
    void (async () => {
      await refresh()
      navigate('/', { replace: true })
    })()
  }, [flow.errorCode, refresh, navigate])

  function exitToHome() {
    navigate('/', { replace: true })
  }

  useEffect(() => {
    if (status !== 'anonymous') return
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape') exitToHome()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [status, navigate])

  if (status === 'loading' || status === 'authenticated') {
    return (
      <SiteShell onOpenAuth={() => undefined} onOpenSettings={() => undefined}>
        {null}
      </SiteShell>
    )
  }

  return (
    <SiteShell
      authOpen
      authPanel={<AuthPanel flow={flow} onExit={exitToHome} />}
      onOpenAuth={() => undefined}
      onOpenSettings={() => undefined}
    >
      {null}
    </SiteShell>
  )
}
