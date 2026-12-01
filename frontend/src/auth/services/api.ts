import type { AuthConfig } from '../config'
import type { ApiEnvelope, ApiUser, AuthErrorData, CheckPhoneData, OtpSendData } from '../types'

export type { ApiEnvelope, ApiUser }

function getCookie(name: string): string | null {
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`))
  return match ? decodeURIComponent(match[1]) : null
}

export class AuthApiError extends Error {
  code: string
  status: number
  data: AuthErrorData | null

  constructor(message: string, code: string, status: number, data: AuthErrorData | null = null) {
    super(message)
    this.name = 'AuthApiError'
    this.code = code
    this.status = status
    this.data = data
  }
}

export function createAuthApi(config: AuthConfig) {
  const base = config.apiBaseUrl.replace(/\/$/, '')

  async function ensureCsrf(forceRefresh = false): Promise<string> {
    const existing = getCookie('csrftoken')
    if (existing && !forceRefresh) return existing
    const res = await fetch(`${base}/api/auth/csrf/`, {
      method: 'GET',
      credentials: 'include',
    })
    const json = (await res.json()) as ApiEnvelope<{ csrfToken: string }>
    return json.data?.csrfToken || getCookie('csrftoken') || ''
  }

  async function request<T>(path: string, init: RequestInit = {}): Promise<ApiEnvelope<T>> {
    const method = (init.method || 'GET').toUpperCase()
    const headers = new Headers(init.headers || {})
    headers.set('Accept', 'application/json')
    if (method !== 'GET' && method !== 'HEAD') {
      headers.set('Content-Type', 'application/json')
      const csrf = await ensureCsrf()
      if (csrf) headers.set('X-CSRFToken', csrf)
    }

    const res = await fetch(`${base}${path}`, {
      ...init,
      method,
      headers,
      credentials: 'include',
    })

    let json: ApiEnvelope<T>
    try {
      json = (await res.json()) as ApiEnvelope<T>
    } catch {
      throw new AuthApiError('پاسخ نامعتبر از سرور دریافت شد.', 'INVALID_RESPONSE', res.status)
    }

    if (!res.ok || json.success === false) {
      throw new AuthApiError(
        json.message || 'خطایی رخ داد.',
        json.code || 'ERROR',
        res.status,
        (json.data as AuthErrorData | null) ?? null,
      )
    }
    return json
  }

  return {
    ensureCsrf,
    checkPhone: (phone: string) =>
      request<CheckPhoneData>('/api/auth/check-phone/', {
        method: 'POST',
        body: JSON.stringify({ phone }),
      }),
    register: (phone: string) =>
      request<OtpSendData>('/api/auth/register/', {
        method: 'POST',
        body: JSON.stringify({ phone }),
      }),
    sendOtp: (phone: string, purpose: 'login' | 'password_reset') =>
      request<OtpSendData>('/api/auth/otp/send/', {
        method: 'POST',
        body: JSON.stringify({ phone, purpose }),
      }),
    verifyRegister: (phone: string, otp: string) =>
      request<{ user: ApiUser; nextStep: string }>('/api/auth/otp/verify/', {
        method: 'POST',
        body: JSON.stringify({ phone, purpose: 'register', otp }),
      }),
    completeProfile: (payload: {
      firstName: string
      lastName: string
      email?: string
      password: string
      passwordConfirm: string
    }) =>
      request<{ user: ApiUser }>('/api/auth/register/complete/', {
        method: 'POST',
        body: JSON.stringify(payload),
      }),
    loginOtp: (phone: string, otp: string) =>
      request<{ user: ApiUser; nextStep?: string }>('/api/auth/login/otp/', {
        method: 'POST',
        body: JSON.stringify({ phone, otp }),
      }),
    loginPassword: (phone: string, password: string) =>
      request<{ user: ApiUser; nextStep?: string }>('/api/auth/login/password/', {
        method: 'POST',
        body: JSON.stringify({ phone, password }),
      }),
    setPassword: (password: string, passwordConfirm: string) =>
      request<{ hasPassword: boolean }>('/api/auth/password/set/', {
        method: 'POST',
        body: JSON.stringify({ password, passwordConfirm }),
      }),
    changePassword: (currentPassword: string, newPassword: string, newPasswordConfirm: string) =>
      request<{ hasPassword: boolean }>('/api/auth/password/change/', {
        method: 'POST',
        body: JSON.stringify({ currentPassword, newPassword, newPasswordConfirm }),
      }),
    resetPassword: (phone: string) =>
      request<OtpSendData>('/api/auth/password/reset/', {
        method: 'POST',
        body: JSON.stringify({ phone }),
      }),
    verifyResetOtp: (phone: string, otp: string) =>
      request<{ phone: string; nextStep: string }>('/api/auth/otp/verify/', {
        method: 'POST',
        body: JSON.stringify({ phone, purpose: 'password_reset', otp }),
      }),
    confirmReset: (newPassword: string, newPasswordConfirm: string) =>
      request<{ user: ApiUser }>('/api/auth/password/reset/confirm/', {
        method: 'POST',
        body: JSON.stringify({ newPassword, newPasswordConfirm }),
      }),
    me: () => request<{ user: ApiUser }>('/api/auth/me/'),
    logout: async () => {
      // Login rotates the CSRF cookie; refresh before logout mutation.
      await ensureCsrf(true)
      return request<null>('/api/auth/logout/', { method: 'POST', body: '{}' })
    },
  }
}

export type AuthApi = ReturnType<typeof createAuthApi>
