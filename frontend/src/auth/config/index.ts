export type AuthBrandConfig = {
  appName: string
  primaryColor: string
  logoUrl?: string
  heroUrl?: string
}

export type AuthConfig = {
  apiBaseUrl: string
  otpLength: number
  brand: AuthBrandConfig
}

export function createAuthConfig(
  partial?: Partial<AuthConfig> & { brand?: Partial<AuthBrandConfig> },
): AuthConfig {
  const otpFromEnv = Number(import.meta.env.VITE_OTP_LENGTH ?? 6)
  return {
    apiBaseUrl: partial?.apiBaseUrl ?? import.meta.env.VITE_API_BASE_URL ?? '',
    otpLength: partial?.otpLength ?? (Number.isFinite(otpFromEnv) && otpFromEnv > 0 ? otpFromEnv : 6),
    brand: {
      appName: partial?.brand?.appName ?? import.meta.env.VITE_APP_NAME ?? 'سامانه',
      primaryColor: partial?.brand?.primaryColor ?? import.meta.env.VITE_PRIMARY_COLOR ?? '#70C5F5',
      logoUrl: partial?.brand?.logoUrl ?? '/brand/logo.svg',
      heroUrl: partial?.brand?.heroUrl ?? '/brand/hero.png',
    },
  }
}
