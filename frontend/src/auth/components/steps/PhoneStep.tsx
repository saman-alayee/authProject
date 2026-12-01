import { useEffect, useRef } from 'react'
import type { AuthFlowController } from '../../hooks/useAuthFlow'
import { normalizePhoneInput } from '../../validators/phone'
import { BrandLogo } from '../BrandLogo'
import { Alert } from '../ui/Alert'

type Props = {
  flow: AuthFlowController
}

export function PhoneStep({ flow }: Props) {
  const inputRef = useRef<HTMLInputElement>(null)
  const isEdit = Boolean(flow.editFrom)

  useEffect(() => {
    inputRef.current?.focus()
    if (isEdit) inputRef.current?.select()
  }, [isEdit])

  return (
    <div className="auth-card-body">
      <div className="auth-card-top">
        <BrandLogo size={36} />
      </div>

      <h1 className="auth-title">ورود یا ثبت‌نام</h1>
      <p className="auth-subtitle">شماره موبایل خود را وارد کنید:</p>

      {flow.error && <Alert>{flow.error}</Alert>}
      {flow.info && <Alert tone="info">{flow.info}</Alert>}

      <form
        className="auth-form"
        onSubmit={(e) => {
          e.preventDefault()
          flow.submitPhone()
        }}
      >
        <input
          ref={inputRef}
          className="auth-input phone-input"
          inputMode="tel"
          autoComplete="tel"
          placeholder="شماره موبایل"
          value={flow.phone}
          onChange={(e) => flow.setPhone(normalizePhoneInput(e.target.value))}
          disabled={flow.loading}
          dir="ltr"
        />
        <button className="btn-primary" type="submit" disabled={flow.loading}>
          {flow.loading ? '...' : 'ادامه'}
        </button>
      </form>
    </div>
  )
}
