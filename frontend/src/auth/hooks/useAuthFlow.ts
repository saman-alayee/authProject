import { useEffect, useRef, useState } from 'react'
import { useAuth } from '../context/AuthContext'
import { mapCheckPhoneNextStep, otpStepForPurpose } from '../flow/nextStep'
import { AuthApiError } from '../services/api'
import type { ApiUser, AuthStep, OtpPurpose, OtpSendData, ProfileForm } from '../types'
import { passwordRulesSatisfied } from '../utils/passwordRules'
import { isValidIranMobile, normalizePhoneInput } from '../validators/phone'
import { useAsyncAction } from './useAsyncAction'
import { useCountdown } from './useCountdown'

const EMPTY_PROFILE: ProfileForm = { firstName: '', lastName: '', email: '' }

function isEmailLike(value: string): boolean {
  if (!value) return true
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)
}

export function useAuthFlow(open: boolean) {
  const { api, setUser, user, status, logout, config } = useAuth()
  const { loading, error, errorCode, info, setError, setInfo, run } = useAsyncAction()

  const [step, setStep] = useState<AuthStep>('phone')
  const [phone, setPhone] = useState('')
  const [otp, setOtp] = useState('')
  const [password, setPassword] = useState('')
  const [password2, setPassword2] = useState('')
  const [profile, setProfileState] = useState<ProfileForm>(EMPTY_PROFILE)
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
  const awaitingProfileRef = useRef(false)
  const wasOpenRef = useRef(false)

  useEffect(() => {
    purposeRef.current = purpose
  }, [purpose])

  useEffect(() => {
    phoneRef.current = phone
  }, [phone])

  useEffect(() => {
    const justOpened = open && !wasOpenRef.current
    wasOpenRef.current = open
    if (!open) return

    if (user && !user.profileCompleted) {
      awaitingProfileRef.current = true
      setStep('complete_profile')
      setPhone(user.phone)
      phoneRef.current = user.phone
      setError(null)
      setInfo(null)
      return
    }

    if (!justOpened || awaitingProfileRef.current) return

    verifyLockRef.current = false
    setStep('phone')
    setOtp('')
    setPassword('')
    setPassword2('')
    setProfileState(EMPTY_PROFILE)
    setError(null)
    setInfo(null)
    setDebugOtp(null)
    setEditFrom(null)
  }, [open, setError, setInfo, user])

  useEffect(() => {
    if (status === 'authenticated' && user?.profileCompleted) {
      awaitingProfileRef.current = false
    }
  }, [status, user])

  function setProfile(patch: Partial<ProfileForm>) {
    setProfileState((prev) => ({ ...prev, ...patch }))
  }

  function applyOtpSendData(data: Pick<OtpSendData, 'resendAvailableIn' | 'debugOtp'>) {
    setResendIn(data.resendAvailableIn)
    countdown.restart(data.resendAvailableIn)
    setDebugOtp(data.debugOtp ?? null)
    if (data.debugOtp) {
      setOtp(data.debugOtp)
      setInfo(`حالت تست: کد تأیید شما ${data.debugOtp} است.`)
    }
  }

  function applyAuthenticatedUser(nextUser: ApiUser, nextStep?: string) {
    setUser(nextUser)
    if (!nextUser.profileCompleted || nextStep === 'complete_profile') {
      awaitingProfileRef.current = true
      setStep('complete_profile')
      return
    }
    awaitingProfileRef.current = false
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
        awaitingProfileRef.current = true
        setUser(res.data.user)
        setPassword('')
        setPassword2('')
        setProfileState(EMPTY_PROFILE)
        setStep('complete_profile')
        setInfo(null)
        setError(null)
        return
      }
      if (activePurpose === 'login') {
        const res = await api.loginOtp(phoneNumber, code)
        applyAuthenticatedUser(res.data.user, res.data.nextStep)
        return
      }
      // password_reset: verify OTP now; only then open new-password step.
      await api.verifyResetOtp(phoneNumber, code)
      setOtp('')
      setDebugOtp(null)
      setPassword('')
      setPassword2('')
      setInfo(null)
      setError(null)
      setStep('new_password')
      verifyLockRef.current = false
    } catch (err) {
      verifyLockRef.current = false
      // On OTP page only: expired/consumed code → allow immediate resend.
      if (
        activePurpose === 'password_reset' &&
        err instanceof AuthApiError &&
        (err.code === 'OTP_EXPIRED' || err.code === 'OTP_CONSUMED' || err.code === 'OTP_MAX_ATTEMPTS')
      ) {
        countdown.restart(0)
        setDebugOtp(null)
      }
      throw err
    }
  }

  async function dispatchOtp(
    nextPurpose: OtpPurpose,
    phoneNumber: string,
    options?: { announceResend?: boolean },
  ) {
    verifyLockRef.current = false
    let data: OtpSendData
    if (nextPurpose === 'register') {
      data = (await api.register(phoneNumber)).data
    } else if (nextPurpose === 'password_reset') {
      data = (await api.resetPassword(phoneNumber)).data
    } else {
      data = (await api.sendOtp(phoneNumber, 'login')).data
    }

    purposeRef.current = nextPurpose
    phoneRef.current = phoneNumber
    setPurpose(nextPurpose)
    setPhone(phoneNumber)
    setStep(otpStepForPurpose(nextPurpose))
    applyOtpSendData(data)

    if (data.debugOtp) {
      // Hybrid/test: keep OTP visible on screen for confirmation.
      return
    }

    setOtp('')
    setInfo(options?.announceResend ? 'کد جدید ارسال شد.' : null)
  }

  function goEditNumber() {
    verifyLockRef.current = false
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
      applyAuthenticatedUser(res.data.user, res.data.nextStep)
    })
  }

  function startReset() {
    void run(async () => {
      await dispatchOtp('password_reset', phoneRef.current || phone)
    })
  }

  function abortResetToLogin(message = 'تغییر رمز عبور و ورود انجام نشد') {
    verifyLockRef.current = false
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

  function submitProfile() {
    const firstName = profile.firstName.trim()
    const lastName = profile.lastName.trim()
    const email = profile.email.trim()

    if (firstName.length < 2) {
      setError('نام باید حداقل ۲ کاراکتر باشد.')
      return
    }
    if (lastName.length < 2) {
      setError('نام خانوادگی باید حداقل ۲ کاراکتر باشد.')
      return
    }
    if (!isEmailLike(email)) {
      setError('ایمیل معتبر نیست.')
      return
    }
    if (!passwordRulesSatisfied(password)) {
      setError('رمز عبور شرایط لازم را ندارد.')
      return
    }
    if (password !== password2) {
      setError('تکرار رمز عبور مطابقت ندارد.')
      return
    }

    void run(async () => {
      const res = await api.completeProfile({
        firstName,
        lastName,
        email: email || undefined,
        password,
        passwordConfirm: password2,
      })
      awaitingProfileRef.current = false
      setUser(res.data.user)
      setInfo(null)
      setError(null)
    })
  }

  function resendOtp() {
    if (!countdown.isDone) return
    void run(async () => {
      await dispatchOtp(purposeRef.current, phoneRef.current || phone, { announceResend: true })
    })
  }

  return {
    status,
    user,
    logout,
    step,
    setStep,
    phone,
    setPhone,
    otp,
    setOtp,
    password,
    setPassword,
    password2,
    setPassword2,
    profile,
    setProfile,
    hasPassword,
    loading,
    error,
    errorCode,
    info,
    debugOtp,
    countdown,
    editFrom,
    otpLength,
    awaitingProfile: awaitingProfileRef.current || step === 'complete_profile',
    goEditNumber,
    submitPhone,
    startLoginOtp,
    submitOtp,
    submitPasswordLogin,
    startReset,
    confirmReset,
    submitProfile,
    resendOtp,
  }
}

export type AuthFlowController = ReturnType<typeof useAuthFlow>
