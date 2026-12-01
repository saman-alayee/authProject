import { useEffect, useRef, type ClipboardEvent, type KeyboardEvent } from 'react'
import { normalizeAsciiDigits } from '../utils/digits'

type Props = {
  length?: number
  value: string
  onChange: (value: string) => void
  onComplete?: (value: string) => void
  disabled?: boolean
  /** When false, parent-driven fills (e.g. debug OTP) will not auto-submit. */
  autoSubmit?: boolean
  ariaLabel?: string
}

export function OtpInput({
  length = 6,
  value,
  onChange,
  onComplete,
  disabled = false,
  autoSubmit = true,
  ariaLabel = 'کد تأیید',
}: Props) {
  const inputsRef = useRef<Array<HTMLInputElement | null>>([])
  const digits = Array.from({ length }, (_, i) => value[i] ?? '')
  const completedRef = useRef('')
  const lastTypedRef = useRef(false)

  useEffect(() => {
    inputsRef.current[0]?.focus()
  }, [])

  useEffect(() => {
    if (!autoSubmit) return
    // Only auto-submit after user typing/paste, not programmatic value injection.
    if (!lastTypedRef.current) return
    if (value.length === length && value !== completedRef.current) {
      completedRef.current = value
      lastTypedRef.current = false
      onComplete?.(value)
    }
    if (value.length < length) completedRef.current = ''
  }, [value, length, onComplete, autoSubmit])

  function updateAt(index: number, char: string) {
    lastTypedRef.current = true
    const next = digits.slice()
    next[index] = char
    onChange(next.join('').slice(0, length))
  }

  function handleChange(index: number, raw: string) {
    const digit = normalizeAsciiDigits(raw).slice(-1)
    if (!digit) {
      updateAt(index, '')
      return
    }
    updateAt(index, digit)
    if (index < length - 1) inputsRef.current[index + 1]?.focus()
  }

  function handleKeyDown(index: number, e: KeyboardEvent<HTMLInputElement>) {
    if (e.key === 'Backspace') {
      if (digits[index]) {
        updateAt(index, '')
      } else if (index > 0) {
        inputsRef.current[index - 1]?.focus()
        updateAt(index - 1, '')
      }
      e.preventDefault()
    }
    if (e.key === 'ArrowLeft' && index > 0) inputsRef.current[index - 1]?.focus()
    if (e.key === 'ArrowRight' && index < length - 1) inputsRef.current[index + 1]?.focus()
  }

  function handlePaste(e: ClipboardEvent<HTMLInputElement>) {
    e.preventDefault()
    const pasted = normalizeAsciiDigits(e.clipboardData.getData('text')).slice(0, length)
    if (!pasted) return
    lastTypedRef.current = true
    onChange(pasted)
    const focusIndex = Math.min(pasted.length, length - 1)
    inputsRef.current[focusIndex]?.focus()
  }

  return (
    <div className="otp-row" role="group" aria-label={ariaLabel} dir="ltr">
      {digits.map((digit, index) => (
        <input
          key={index}
          ref={(el) => {
            inputsRef.current[index] = el
          }}
          className={`otp-cell${digit ? ' filled' : ''}`}
          inputMode="numeric"
          autoComplete={index === 0 ? 'one-time-code' : 'off'}
          maxLength={1}
          value={digit}
          disabled={disabled}
          aria-label={`${ariaLabel} رقم ${index + 1}`}
          onChange={(e) => handleChange(index, e.target.value)}
          onKeyDown={(e) => handleKeyDown(index, e)}
          onPaste={handlePaste}
        />
      ))}
    </div>
  )
}
