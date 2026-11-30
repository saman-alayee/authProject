import { useEffect, type ComponentType } from 'react'
import type { AuthFlowController } from '../hooks/useAuthFlow'
import type { AuthStep } from '../types'
import { CompleteProfileStep } from './steps/CompleteProfileStep'
import { NewPasswordStep } from './steps/NewPasswordStep'
import { OtpStep } from './steps/OtpStep'
import { PasswordLoginStep } from './steps/PasswordLoginStep'
import { PhoneStep } from './steps/PhoneStep'
import { LoadingOverlay } from './ui/LoadingSpinner'

type Props = {
  open: boolean
  onClose: () => void
  flow: AuthFlowController
}

type StepComponent = ComponentType<{ flow: AuthFlowController }>

const STEP_REGISTRY: Record<AuthStep, StepComponent> = {
  phone: PhoneStep,
  otp_register: ({ flow }) => <OtpStep flow={flow} variant="otp_register" />,
  otp_login: ({ flow }) => <OtpStep flow={flow} variant="otp_login" />,
  otp_reset: ({ flow }) => <OtpStep flow={flow} variant="otp_reset" />,
  password: PasswordLoginStep,
  new_password: NewPasswordStep,
  complete_profile: CompleteProfileStep,
}

export function AuthModal({ open, onClose, flow }: Props) {
  const canDismiss = flow.step !== 'complete_profile'

  useEffect(() => {
    if (!open) return
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape' && canDismiss) onClose()
    }
    window.addEventListener('keydown', onKey)
    return () => window.removeEventListener('keydown', onKey)
  }, [open, onClose, canDismiss])

  if (!open) return null

  const Step = STEP_REGISTRY[flow.step]

  return (
    <div className="auth-overlay" role="dialog" aria-modal="true">
      {canDismiss ? (
        <button type="button" className="auth-backdrop" aria-label="بستن" onClick={onClose} />
      ) : (
        <div className="auth-backdrop" aria-hidden="true" />
      )}
      <div className={`auth-card${flow.loading ? ' is-loading' : ''}`}>
        <Step flow={flow} />
        {flow.loading && <LoadingOverlay label="لطفاً صبر کنید..." />}
      </div>
    </div>
  )
}
