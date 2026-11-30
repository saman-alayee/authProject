import type { AuthNextStep, AuthStep } from '../types'

/** Map backend nextStep hints to UI stages. */
export function mapCheckPhoneNextStep(nextStep: AuthNextStep | string): AuthStep {
  switch (nextStep) {
    case 'register':
      return 'otp_register'
    case 'login_otp':
      return 'otp_login'
    case 'login_choice':
      return 'password'
    default:
      return 'phone'
  }
}

export function otpStepForPurpose(purpose: 'register' | 'login' | 'password_reset'): AuthStep {
  if (purpose === 'register') return 'otp_register'
  if (purpose === 'password_reset') return 'otp_reset'
  return 'otp_login'
}
