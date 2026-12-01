import { useState } from 'react'
import { toEnglishDigits } from '../../utils/digits'

type Props = {
  value: string
  onChange: (value: string) => void
  placeholder?: string
  disabled?: boolean
  autoComplete?: string
  autoFocus?: boolean
}

export function PasswordField({
  value,
  onChange,
  placeholder = 'رمز عبور',
  disabled,
  autoComplete,
  autoFocus,
}: Props) {
  const [visible, setVisible] = useState(false)

  return (
    <div className="password-wrap">
      <input
        className="auth-input"
        type={visible ? 'text' : 'password'}
        value={value}
        onChange={(e) => onChange(toEnglishDigits(e.target.value))}
        placeholder={placeholder}
        autoComplete={autoComplete}
        disabled={disabled}
        autoFocus={autoFocus}
        dir="rtl"
      />
      <button
        type="button"
        className="eye"
        onClick={() => setVisible((v) => !v)}
        aria-label={visible ? 'مخفی کردن رمز عبور' : 'نمایش رمز عبور'}
        tabIndex={-1}
      >
        <svg className="eye-icon" viewBox="0 0 24 24" aria-hidden="true">
          <path
            d="M2 12s3.5-6 10-6 10 6 10 6-3.5 6-10 6S2 12 2 12Z"
            fill="none"
            stroke="currentColor"
            strokeWidth="1.7"
            strokeLinecap="round"
            strokeLinejoin="round"
          />
          <circle cx="12" cy="12" r="3" fill="none" stroke="currentColor" strokeWidth="1.7" />
          {!visible && (
            <path
              d="M4 4L20 20"
              fill="none"
              stroke="currentColor"
              strokeWidth="1.7"
              strokeLinecap="round"
            />
          )}
        </svg>
      </button>
    </div>
  )
}
