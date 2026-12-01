import { type ComponentType } from 'react'
import type { AuthFlowController } from '../hooks/useAuthFlow'
import type { AuthStep } from '../types'
import { NewPasswordStep } from './steps/NewPasswordStep'
import { OtpStep } from './steps/OtpStep'
import { PasswordLoginStep } from './steps/PasswordLoginStep'
import { PhoneStep } from './steps/PhoneStep'
import { LoadingOverlay } from './ui/LoadingSpinner'

type Props = {
  flow: AuthFlowController
  onExit: () => void
}

type StepComponent = ComponentType<{ flow: AuthFlowController }>

const STEP_REGISTRY: Record<AuthStep, StepComponent> = {
  phone: PhoneStep,
  otp_register: ({ flow }) => <OtpStep flow={flow} variant="otp_register" />,
  otp_login: ({ flow }) => <OtpStep flow={flow} variant="otp_login" />,
  otp_reset: ({ flow }) => <OtpStep flow={flow} variant="otp_reset" />,
  password: PasswordLoginStep,
  new_password: NewPasswordStep,
}

export function AuthPanel({ flow, onExit }: Props) {
  const Step = STEP_REGISTRY[flow.step]

  return (
    <div
      className={`auth-card auth-card--header${flow.loading ? ' is-loading' : ''}`}
      role="dialog"
      aria-modal="true"
      aria-label="ورود یا ثبت‌نام"
    >
      <div className="auth-panel-chrome">
        <span className="auth-panel-eyebrow">حساب کاربری</span>
        <button
          type="button"
          className="auth-panel-close"
          aria-label="بستن"
          onClick={onExit}
          disabled={flow.loading}
        >
          ×
        </button>
      </div>

      <Step flow={flow} />

      <div className="auth-exit-row">
        <button type="button" className="link-btn auth-exit-link" onClick={onExit} disabled={flow.loading}>
          انصراف
        </button>
      </div>

      {flow.loading && <LoadingOverlay label="لطفاً صبر کنید..." />}
    </div>
  )
}
