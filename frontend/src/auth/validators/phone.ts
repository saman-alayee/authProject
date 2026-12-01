import { normalizeAsciiDigits, toEnglishDigits } from '../utils/digits'

export function normalizePhoneInput(value: string): string {
  return normalizeAsciiDigits(value, '+')
}

export function isValidIranMobile(value: string): boolean {
  const digits = toEnglishDigits(value).replace(/\D/g, '')
  if (/^09\d{9}$/.test(digits)) return true
  if (/^9\d{9}$/.test(digits)) return true
  if (/^989\d{9}$/.test(digits)) return true
  return false
}

export function toDisplayPhone(value: string): string {
  const digits = toEnglishDigits(value).replace(/\D/g, '')
  if (digits.length === 11 && digits.startsWith('09')) {
    // Use narrow no-break spaces so digit groups stay one LTR run in RTL UIs.
    return `${digits.slice(0, 4)}\u202F${digits.slice(4, 7)}\u202F${digits.slice(7)}`
  }
  if (digits.length === 10 && digits.startsWith('9')) {
    return toDisplayPhone(`0${digits}`)
  }
  return digits || value
}
