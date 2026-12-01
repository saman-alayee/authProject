export type AuthStep =
  | 'phone'
  | 'otp_register'
  | 'otp_login'
  | 'password'
  | 'otp_reset'
  | 'new_password'
  | 'complete_profile'

export type OtpPurpose = 'register' | 'login' | 'password_reset'

/** Server-driven next steps from check-phone / verify APIs. */
export type AuthNextStep =
  | 'register'
  | 'login_otp'
  | 'login_choice'
  | 'complete_profile'
  | 'set_new_password'
  | 'set_password_optional'

export type ApiUser = {
  id: string
  phone: string
  firstName: string
  lastName: string
  fullName: string
  email: string | null
  hasPassword: boolean
  profileCompleted: boolean
}

export type ApiEnvelope<T> = {
  success: boolean
  code: string
  message: string
  data: T
  errors?: Record<string, string[]> | null
}

export type OtpSendData = {
  phone: string
  purpose: string
  expiresIn: number
  resendAvailableIn: number
  testMode?: boolean
  debugOtp?: string
}

export type CheckPhoneData = {
  phone: string
  exists: boolean
  hasPassword: boolean
  nextStep: AuthNextStep | string
}

export type AuthErrorData = {
  nextStep?: AuthNextStep | string
  retryAfter?: number
  provider?: string
}

export type ProfileForm = {
  firstName: string
  lastName: string
  email: string
}
