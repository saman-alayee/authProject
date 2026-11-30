import type { AuthFlowController } from '../../hooks/useAuthFlow'
import { PASSWORD_RULES } from '../../utils/passwordRules'
import { BrandLogo } from '../BrandLogo'
import { Alert } from '../ui/Alert'
import { PasswordField } from '../ui/PasswordField'

type Props = {
  flow: AuthFlowController
}

export function NewPasswordStep({ flow }: Props) {
  return (
    <div className="auth-card-body">
      <div className="auth-card-top center">
        <BrandLogo size={40} />
      </div>

      <h1 className="auth-title center">رمز عبور جدید</h1>
      <p className="auth-subtitle center">یک رمز جدید تعیین کنید:</p>

      {flow.error && <Alert>{flow.error}</Alert>}
      {flow.info && <Alert tone="info">{flow.info}</Alert>}

      <form
        className="auth-form"
        onSubmit={(e) => {
          e.preventDefault()
          flow.confirmReset()
        }}
      >
        <PasswordField
          value={flow.password}
          onChange={flow.setPassword}
          placeholder="رمز عبور جدید"
          autoComplete="new-password"
          disabled={flow.loading}
          autoFocus
        />
        <PasswordField
          value={flow.password2}
          onChange={flow.setPassword2}
          placeholder="تکرار رمز عبور جدید"
          autoComplete="new-password"
          disabled={flow.loading}
        />

        <ul className="password-rules">
          {PASSWORD_RULES.map((rule) => {
            const ok = rule.test(flow.password)
            return (
              <li key={rule.id} className={ok ? 'ok' : ''}>
                <span className="rule-dot" aria-hidden="true" />
                {rule.label}
              </li>
            )
          })}
        </ul>

        <button className="btn-primary" type="submit" disabled={flow.loading}>
          {flow.loading ? '...' : 'تایید'}
        </button>
      </form>
    </div>
  )
}
