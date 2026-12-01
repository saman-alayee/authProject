import type { AuthFlowController } from '../../hooks/useAuthFlow'
import type { AuthStep } from '../../types'
import { BrandLogo } from '../BrandLogo'
import { OtpInput } from '../OtpInput'
import { Alert } from '../ui/Alert'
import { PhoneRow } from '../ui/PhoneRow'

type Variant = Extract<AuthStep, 'otp_register' | 'otp_login' | 'otp_reset'>

type Props = {
  flow: AuthFlowController
  variant: Variant
}

const COPY: Record<
  Variant,
  { message: string | string[]; footer: 'password' | 'back' | null }
> = {
  otp_register: {
    message: [
      'حساب کاربری با این شماره وجود ندارد.',
      'برای ساخت حساب جدید، کد ارسال‌شده را وارد کنید.',
    ],
    footer: null,
  },
  otp_login: {
    message: 'کد ارسال شده را وارد کنید.',
    footer: 'password',
  },
  otp_reset: {
    message: 'کد ارسال شده را وارد کنید.',
    footer: 'back',
  },
}

export function OtpStep({ flow, variant }: Props) {
  const copy = COPY[variant]
  const seconds = flow.countdown.seconds
  const canResend = flow.countdown.isDone

  return (
    <div className="auth-card-body">
      <div className="auth-card-top">
        <BrandLogo size={36} />
      </div>

      <h1 className="auth-title">تایید شماره موبایل</h1>
      <PhoneRow phone={flow.phone} onEdit={flow.goEditNumber} />

      {Array.isArray(copy.message) ? (
        <div className="auth-message-block">
          {copy.message.map((line) => (
            <p key={line} className="auth-message">
              {line}
            </p>
          ))}
        </div>
      ) : (
        <p className="auth-message">{copy.message}</p>
      )}

      {flow.error && <Alert>{flow.error}</Alert>}
      {flow.info && <Alert tone="info">{flow.info}</Alert>}

      <div className="otp-stack">
        <OtpInput
          length={flow.otpLength}
          value={flow.otp}
          onChange={flow.setOtp}
          onComplete={(code) => flow.submitOtp(code)}
          autoSubmit={!flow.debugOtp}
          disabled={flow.loading}
        />

        {flow.debugOtp && (
          <button
            type="button"
            className="btn-primary"
            disabled={flow.loading || flow.otp.length < flow.otpLength}
            onClick={() => flow.submitOtp(flow.otp || flow.debugOtp || '')}
          >
            {flow.loading ? '...' : 'تأیید کد'}
          </button>
        )}

        <button
          type="button"
          className={`btn-resend${canResend ? ' ready' : ''}`}
          disabled={!canResend || flow.loading}
          onClick={flow.resendOtp}
        >
          {canResend ? 'ارسال مجدد کد' : `ارسال مجدد کد (${toPersianDigits(seconds)} ثانیه)`}
        </button>
      </div>

      {copy.footer === 'password' && (
        <button
          type="button"
          className="link-btn footer-link footer-link-muted"
          onClick={() => {
            flow.setPassword('')
            flow.setOtp('')
            flow.setStep('password')
          }}
        >
          ورود با رمز عبور
        </button>
      )}

      {copy.footer === 'back' && (
        <button
          type="button"
          className="link-btn footer-link"
          onClick={() => {
            flow.setOtp('')
            flow.setStep('password')
          }}
        >
          بازگشت
        </button>
      )}
    </div>
  )
}

function toPersianDigits(value: number): string {
  return String(value).replace(/\d/g, (d) => '۰۱۲۳۴۵۶۷۸۹'[Number(d)])
}
