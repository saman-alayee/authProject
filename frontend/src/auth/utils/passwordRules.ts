export type PasswordRuleId = 'minLength' | 'letterAndNumber'

export type PasswordRule = {
  id: PasswordRuleId
  label: string
  test: (value: string) => boolean
}

export const PASSWORD_RULES: PasswordRule[] = [
  {
    id: 'minLength',
    label: 'حداقل ۸ کاراکتر داشته باشد.',
    test: (value) => value.length >= 8,
  },
  {
    id: 'letterAndNumber',
    label: 'شامل یک عدد و یک حرف انگلیسی باشد.',
    test: (value) => /[A-Za-z]/.test(value) && /\d/.test(value),
  },
]

export function passwordRulesSatisfied(value: string): boolean {
  return PASSWORD_RULES.every((rule) => rule.test(value))
}
