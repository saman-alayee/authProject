import { useEffect, useRef, useState } from 'react'
import { AUTH_WELCOME_FLAG, useAuth } from '../context/AuthContext'
import { mapCheckPhoneNextStep, otpStepForPurpose } from '../flow/nextStep'
import { isAuthStep } from '../flow/steps'
import { AuthApiError } from '../services/api'
import type { ApiUser, AuthStep, OtpPurpose, OtpSendData } from '../types'
import { passwordRulesSatisfied } from '../utils/passwordRules'
import { isValidIranMobile, normalizePhoneInput } from '../validators/phone'
import { useAsyncAction } from './useAsyncAction'
import { useCountdown } from './useCountdown'

type Options = {
  active: boolean
  /** Called whenever the UI step changes (for browser history sync). */
  onStepChange?: (step: AuthStep) => void
}

export function useAuthFlow({ active, onStepChange }: Options) {
  const { api, setUser, user, status, logout, config } = useAuth()
  const { loading, error, errorCode, info, setError, setInfo, run } = useAsyncAction()

  const [step, setStepState] = useState<AuthStep>('phone')
  const [phone, setPhone] = useState('')
  const [otp, setOtp] = useState('')
  const [password, setPassword] = useState('')
  const [password2, setPassword2] = useState('')
  const [purpose, setPurpose] = useState<OtpPurpose>('login')
  const [hasPassword, setHasPassword] = useState(false)
  const [resendIn, setResendIn] = useState(120)
  const [debugOtp, setDebugOtp] = useState<string | null>(null)
  const [editFrom, setEditFrom] = useState<AuthStep | null>(null)
  const countdown = useCountdown(resendIn)
  const otpLength = config.otpLength

  const purposeRef = useRef<OtpPurpose>('login')
  const phoneRef = useRef('')
  const verifyLockRef = useRef(false)
  const wasActiveRef = useRef(false)
  const resetVerifiedRef = useRef(false)
  const onStepChangeRef = useRef(onStepChange)
  onStepChangeRef.current = onStepChange

  function setStep(next: AuthStep) {
    setStepState(next)
    onStepChangeRef.current?.(next)
  }

  useEffect(() => {
    purposeRef.current = purpose
  }, [purpose])

  useEffect(() => {
    phoneRef.current = phone
  }, [phone])

  useEffect(() => {
    const justOpened = active && !wasActiveRef.current
    wasActiveRef.current = active
    if (!active) return
    if (!justOpened) return

    verifyLockRef.current = false
    resetVerifiedRef.current = false
    setStepState('phone')
    onStepChangeRef.current?.('phone')
    setOtp('')
    setPassword('')
    setPassword2('')
    setError(null)
    setInfo(null)
    setDebugOtp(null)
    setEditFrom(null)
  }, [active, setError, setInfo])

  function applyOtpSendData(data: Pick<OtpSendData, 'resendAvailableIn' | 'debugOtp'>) {
    setResendIn(data.resendAvailableIn)
    countdown.restart(data.resendAvailableIn)
    setDebugOtp(data.debugOtp ?? null)
    if (data.debugOtp) {
      setOtp(data.debugOtp)
      setInfo(`حالت تست: کد تأیید شما ${data.debugOtp} است.`)
    }
  }

  function applyAuthenticatedUser(nextUser: ApiUser) {
    try {
      sessionStorage.setItem(AUTH_WELCOME_FLAG, '1')
    } catch {
      // ignore
    }
    setUser(nextUser)
  }

  function resetTransientFields() {
    setOtp('')
    setPassword('')
    setPassword2('')
    setDebugOtp(null)
    setError(null)
    setInfo(null)
  }

  /** Restore a step from browser history (back/forward). */
  function restoreStep(raw: string | null | undefined) {
    if (!isAuthStep(raw)) {
      setStepState('phone')
      return
    }

    if (raw !== 'phone' && !phoneRef.current) {
      resetVerifiedRef.current = false
      setStepState('phone')
      onStepChangeRef.current?.('phone')
      return
    }

    if (raw === 'new_password' && !resetVerifiedRef.current) {
      resetTransientFields()
      setError('نشست بازیابی رمز منقضی شده است. دوباره تلاش کنید.')
      const fallback: AuthStep = hasPassword ? 'password' : 'phone'
      setStepState(fallback)
      onStepChangeRef.current?.(fallback)
      return
    }

    if (raw === 'otp_reset' && purposeRef.current !== 'password_reset') {
      purposeRef.current = 'password_reset'
      setPurpose('password_reset')
    }
    if (raw === 'otp_login' && purposeRef.current === 'password_reset') {
      purposeRef.current = 'login'
      setPurpose('login')
    }
    if (raw === 'otp_register') {
      purposeRef.current = 'register'
      setPurpose('register')
    }

    if (raw !== 'new_password') {
      resetVerifiedRef.current = raw === 'otp_reset' ? resetVerifiedRef.current : false
    }

    resetTransientFields()
    verifyLockRef.current = false
    setStepState(raw)
  }

  async function verifyOtpCode(
    code: string,
    activePurpose: OtpPurpose,
    phoneNumber: string,
  ): Promise<void> {
    if (verifyLockRef.current) return
    if (code.length < otpLength) {
      setError('کد تأیید را کامل وارد کنید.')
      return
    }

    verifyLockRef.current = true
    try {
      if (activePurpose === 'register') {
        const res = await api.verifyRegister(phoneNumber, code)
        applyAuthenticatedUser(res.data.user)
        setInfo(null)
        setError(null)
        return
      }
      if (activePurpose === 'login') {
        const res = await api.loginOtp(phoneNumber, code)
        applyAuthenticatedUser(res.data.user)
        return
      }
      await api.verifyResetOtp(phoneNumber, code)
      resetVerifiedRef.current = true
      setOtp('')
      setDebugOtp(null)
      setPassword('')
      setPassword2('')
      setInfo(null)
      setError(null)
      setStep('new_password')
    } catch (err) {
      if (
        activePurpose === 'password_reset' &&
        err instanceof AuthApiError &&
        (err.code === 'OTP_EXPIRED' || err.code === 'OTP_CONSUMED' || err.code === 'OTP_MAX_ATTEMPTS')
      ) {
        countdown.restart(0)
        setDebugOtp(null)
      }
      throw err
    } finally {
      // Always release: success redirects away; failure must allow retry.
      verifyLockRef.current = false
    }
  }

  async function dispatchOtp(
    nextPurpose: OtpPurpose,
    phoneNumber: string,
    options?: { announceResend?: boolean; forceResend?: boolean },
  ) {
    verifyLockRef.current = false
    if (nextPurpose === 'password_reset') {
      resetVerifiedRef.current = false
    }

    const forceResend = Boolean(options?.forceResend)
    let data: OtpSendData
    if (nextPurpose === 'register') {
      data = (await api.register(phoneNumber, forceResend)).data
    } else if (nextPurpose === 'password_reset') {
      data = (await api.resetPassword(phoneNumber, forceResend)).data
    } else {
      data = (await api.sendOtp(phoneNumber, 'login', forceResend)).data
    }

    purposeRef.current = nextPurpose
    phoneRef.current = phoneNumber
    setPurpose(nextPurpose)
    setPhone(phoneNumber)
    setStep(otpStepForPurpose(nextPurpose))
    applyOtpSendData(data)

    if (data.debugOtp) {
      return
    }

    setOtp('')
    if (options?.announceResend) {
      setInfo('کد جدید ارسال شد.')
    } else if (data.reused) {
      setInfo(null)
      setError(null)
    } else {
      setInfo(null)
    }
  }

  function goEditNumber() {
    verifyLockRef.current = false
    resetVerifiedRef.current = false
    setEditFrom(step)
    setOtp('')
    setPassword('')
    setPassword2('')
    setError(null)
    setInfo(null)
    setDebugOtp(null)
    setStep('phone')
  }

  function submitPhone() {
    const normalized = normalizePhoneInput(phone)
    if (!isValidIranMobile(normalized)) {
      setError('شماره موبایل معتبر نیست.')
      return
    }
    void run(async () => {
      const res = await api.checkPhone(normalized)
      setPhone(res.data.phone)
      phoneRef.current = res.data.phone
      setHasPassword(res.data.hasPassword)
      setEditFrom(null)

      const uiStep = mapCheckPhoneNextStep(res.data.nextStep)
      if (uiStep === 'otp_register') {
        await dispatchOtp('register', res.data.phone)
        return
      }
      if (uiStep === 'password') {
        setDebugOtp(null)
        setPassword('')
        setStep('password')
        return
      }
      await dispatchOtp('login', res.data.phone)
    })
  }

  function startLoginOtp() {
    void run(async () => {
      await dispatchOtp('login', phoneRef.current || phone)
    })
  }

  function submitOtp(code = otp) {
    const activePurpose = purposeRef.current
    const phoneNumber = phoneRef.current || phone
    void run(async () => {
      await verifyOtpCode(code, activePurpose, phoneNumber)
    })
  }

  function submitPasswordLogin() {
    if (!password) {
      setError('رمز عبور را وارد کنید.')
      return
    }
    void run(async () => {
      const res = await api.loginPassword(phoneRef.current || phone, password)
      applyAuthenticatedUser(res.data.user)
    })
  }

  function startReset() {
    void run(async () => {
      await dispatchOtp('password_reset', phoneRef.current || phone)
    })
  }

  function abortResetToLogin(message = 'تغییر رمز عبور و ورود انجام نشد') {
    verifyLockRef.current = false
    resetVerifiedRef.current = false
    setPassword('')
    setPassword2('')
    setOtp('')
    setDebugOtp(null)
    setInfo(null)
    setError(message)
    setStep('phone')
  }

  function confirmReset() {
    if (!passwordRulesSatisfied(password)) {
      setError('رمز عبور شرایط لازم را ندارد.')
      return
    }
    if (password !== password2) {
      setError('تکرار رمز عبور مطابقت ندارد.')
      return
    }
    void run(async () => {
      try {
        const res = await api.confirmReset(password, password2)
        applyAuthenticatedUser(res.data.user)
      } catch (err) {
        if (err instanceof AuthApiError && err.code === 'RESET_SESSION_EXPIRED') {
          abortResetToLogin(err.message || 'تغییر رمز عبور و ورود انجام نشد')
          return
        }
        throw err
      }
    })
  }

  function resendOtp() {
    if (!countdown.isDone) return
    void run(async () => {
      await dispatchOtp(purposeRef.current, phoneRef.current || phone, {
        announceResend: true,
        forceResend: true,
      })
    })
  }

  return {
    status,
    user,
    logout,
    step,
    setStep,
    restoreStep,
    phone,
    setPhone,
    otp,
    setOtp,
    password,
    setPassword,
    password2,
    setPassword2,
    hasPassword,
    loading,
    error,
    errorCode,
    info,
    debugOtp,
    countdown,
    editFrom,
    otpLength,
    goEditNumber,
    submitPhone,
    startLoginOtp,
    submitOtp,
    submitPasswordLogin,
    startReset,
    confirmReset,
    resendOtp,
  }
}

export type AuthFlowController = ReturnType<typeof useAuthFlow>
