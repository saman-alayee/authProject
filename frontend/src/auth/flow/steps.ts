import type { AuthStep } from '../types'

export const AUTH_STEPS: AuthStep[] = [
  'phone',
  'otp_register',
  'otp_login',
  'password',
  'otp_reset',
  'new_password',
]

export function isAuthStep(value: string | null | undefined): value is AuthStep {
  return Boolean(value && AUTH_STEPS.includes(value as AuthStep))
}
