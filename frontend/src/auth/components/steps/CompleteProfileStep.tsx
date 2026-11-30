import type { AuthFlowController } from '../../hooks/useAuthFlow'
import { PASSWORD_RULES } from '../../utils/passwordRules'
import { BrandLogo } from '../BrandLogo'
import { Alert } from '../ui/Alert'
import { PasswordField } from '../ui/PasswordField'

type Props = {
  flow: AuthFlowController
}

export function CompleteProfileStep({ flow }: Props) {
  const profile = flow.profile

  return (
    <div className="auth-card-body">
      <div className="auth-card-top center">
        <BrandLogo size={40} />
      </div>

      <h1 className="auth-title center">تکمیل ثبت‌نام</h1>
      <p className="auth-subtitle center">اطلاعات پایه حساب را وارد کنید:</p>

      {flow.error && <Alert>{flow.error}</Alert>}
      {flow.info && <Alert tone="info">{flow.info}</Alert>}

      <form
        className="auth-form"
        onSubmit={(e) => {
          e.preventDefault()
          flow.submitProfile()
        }}
      >
        <div className="auth-form-row">
          <input
            className="auth-input"
            autoComplete="given-name"
            placeholder="نام"
            value={profile.firstName}
            onChange={(e) => flow.setProfile({ firstName: e.target.value })}
            disabled={flow.loading}
            autoFocus
          />
          <input
            className="auth-input"
            autoComplete="family-name"
            placeholder="نام خانوادگی"
            value={profile.lastName}
            onChange={(e) => flow.setProfile({ lastName: e.target.value })}
            disabled={flow.loading}
          />
        </div>

        <input
          className="auth-input"
          type="email"
          inputMode="email"
          autoComplete="email"
          placeholder="ایمیل (اختیاری)"
          value={profile.email}
          onChange={(e) => flow.setProfile({ email: e.target.value })}
          disabled={flow.loading}
          dir="ltr"
        />

        <PasswordField
          value={flow.password}
          onChange={flow.setPassword}
          placeholder="رمز عبور"
          autoComplete="new-password"
          disabled={flow.loading}
        />
        <PasswordField
          value={flow.password2}
          onChange={flow.setPassword2}
          placeholder="تکرار رمز عبور"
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
          {flow.loading ? '...' : 'ثبت‌نام'}
        </button>
      </form>
    </div>
  )
}
