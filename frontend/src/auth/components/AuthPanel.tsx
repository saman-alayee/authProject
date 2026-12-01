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
    <div className="auth-page" role="main">
      {/* Decorative dim layer — not clickable, so accidental clicks cannot dismiss the form */}
      <div className="auth-page-bg" aria-hidden="true" />
      <div className={`auth-card${flow.loading ? ' is-loading' : ''}`}>
        <Step flow={flow} />
        <div className="auth-exit-row">
          <button type="button" className="link-btn auth-exit-link" onClick={onExit} disabled={flow.loading}>
            انصراف و بازگشت به صفحه اصلی
          </button>
        </div>
        {flow.loading && <LoadingOverlay label="لطفاً صبر کنید..." />}
      </div>
    </div>
  )
}
