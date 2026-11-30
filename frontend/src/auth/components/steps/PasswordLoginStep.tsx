import type { AuthFlowController } from '../../hooks/useAuthFlow'
import { toDisplayPhone } from '../../validators/phone'
import { BrandLogo } from '../BrandLogo'
import { PhoneText } from '../PhoneText'
import { Alert } from '../ui/Alert'
import { PasswordField } from '../ui/PasswordField'
import { PencilIcon } from '../ui/PencilIcon'

type Props = {
  flow: AuthFlowController
}

export function PasswordLoginStep({ flow }: Props) {
  return (
    <div className="auth-card-body">
      <div className="auth-card-top">
        <BrandLogo size={36} />
      </div>

      <h1 className="auth-title">رمز عبور</h1>

      <div className="phone-row tight">
        <PhoneText value={toDisplayPhone(flow.phone)} className="phone-row-number accent" />
        <button type="button" className="link-btn edit-link" onClick={flow.goEditNumber}>
          <PencilIcon />
          ویرایش شماره
        </button>
      </div>

      <div className="password-label-row">
        <p className="auth-message inline">رمز عبور خود را وارد کنید</p>
        <button type="button" className="link-btn recover-link" onClick={flow.startReset}>
          بازیابی رمز عبور
        </button>
      </div>

      {flow.error && <Alert>{flow.error}</Alert>}
      {flow.info && <Alert tone="info">{flow.info}</Alert>}

      <form
        className="auth-form"
        onSubmit={(e) => {
          e.preventDefault()
          flow.submitPasswordLogin()
        }}
      >
        <PasswordField
          value={flow.password}
          onChange={flow.setPassword}
          placeholder="رمز عبور"
          autoComplete="current-password"
          disabled={flow.loading}
          autoFocus
        />
        <button className="btn-primary" type="submit" disabled={flow.loading}>
          {flow.loading ? '...' : 'ورود'}
        </button>
        <button
          type="button"
          className="btn-ghost"
          disabled={flow.loading}
          onClick={flow.startLoginOtp}
        >
          ورود با رمز یکبار مصرف
        </button>
      </form>
    </div>
  )
}
