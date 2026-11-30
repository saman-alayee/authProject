import { useEffect, useState } from 'react'
import { useAuth } from '../context/AuthContext'
import { mapCheckPhoneNextStep, otpStepForPurpose } from '../flow/nextStep'
import type { AuthStep, OtpPurpose, OtpSendData } from '../types'
import { passwordRulesSatisfied } from '../utils/passwordRules'
import { isValidIranMobile, normalizePhoneInput } from '../validators/phone'
import { useAsyncAction } from './useAsyncAction'
import { useCountdown } from './useCountdown'

export function useAuthFlow(open: boolean) {
  const { api, setUser, user, status, logout, config } = useAuth()
  const { loading, error, info, setError, setInfo, run } = useAsyncAction()

  const [step, setStep] = useState<AuthStep>('phone')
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

  useEffect(() => {
    if (!open) return
    setStep('phone')
    setOtp('')
    setPassword('')
    setPassword2('')
    setError(null)
    setInfo(null)
    setDebugOtp(null)
    setEditFrom(null)
  }, [open, setError, setInfo])

  function applyOtpSendData(data: Pick<OtpSendData, 'resendAvailableIn' | 'debugOtp'>) {
    setResendIn(data.resendAvailableIn)
    countdown.restart(data.resendAvailableIn)
    setDebugOtp(data.debugOtp ?? null)
    if (data.debugOtp) {
      setOtp(data.debugOtp)
      setInfo(`حالت تست: کد شما ${data.debugOtp} است.`)
    }
  }

  async function dispatchOtp(
    nextPurpose: OtpPurpose,
    phoneNumber: string,
    options?: { announceResend?: boolean },
  ) {
    let data: OtpSendData
    if (nextPurpose === 'register') {
      data = (await api.register(phoneNumber)).data
    } else if (nextPurpose === 'password_reset') {
      data = (await api.resetPassword(phoneNumber)).data
    } else {
      data = (await api.sendOtp(phoneNumber, 'login')).data
    }
    setPurpose(nextPurpose)
    setOtp('')
    applyOtpSendData(data)
    setStep(otpStepForPurpose(nextPurpose))
    if (data.debugOtp) return
    setInfo(options?.announceResend ? 'کد جدید ارسال شد.' : null)
  }

  function goEditNumber() {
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
      await dispatchOtp('login', phone)
    })
  }

  function submitOtp(code = otp) {
    if (code.length < otpLength) {
      setError('کد تأیید را کامل وارد کنید.')
      return
    }
    void run(async () => {
      if (purpose === 'register') {
        const res = await api.verifyRegister(phone, code)
        setUser(res.data.user)
        return
      }
      if (purpose === 'login') {
        const res = await api.loginOtp(phone, code)
        setUser(res.data.user)
        return
      }
      setOtp(code)
      setPassword('')
      setPassword2('')
      setStep('new_password')
    })
  }

  function submitPasswordLogin() {
    if (!password) {
      setError('رمز عبور را وارد کنید.')
      return
    }
    void run(async () => {
      const res = await api.loginPassword(phone, password)
      setUser(res.data.user)
    })
  }

  function startReset() {
    void run(async () => {
      await dispatchOtp('password_reset', phone)
    })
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
      const res = await api.confirmReset(phone, otp, password, password2)
      setUser(res.data.user)
    })
  }

  function resendOtp() {
    if (!countdown.isDone) return
    void run(async () => {
      await dispatchOtp(purpose, phone, { announceResend: true })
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
    hasPassword,
    loading,
    error,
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
