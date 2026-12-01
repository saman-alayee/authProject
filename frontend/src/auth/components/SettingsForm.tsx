import { useEffect, useState, type FormEvent } from 'react'
import { useAuth } from '../context/AuthContext'
import { AuthApiError } from '../services/api'
import { PASSWORD_RULES, passwordRulesSatisfied } from '../utils/passwordRules'
import { Alert } from './ui/Alert'
import { LoadingOverlay } from './ui/LoadingSpinner'
import { PasswordField } from './ui/PasswordField'

type Props = {
  onCancel: () => void
}

function isEmailLike(value: string): boolean {
  if (!value) return true
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(value)
}

export function SettingsForm({ onCancel }: Props) {
  const { api, user, setUser } = useAuth()

  const [firstName, setFirstName] = useState('')
  const [lastName, setLastName] = useState('')
  const [email, setEmail] = useState('')
  const [profileError, setProfileError] = useState<string | null>(null)
  const [profileSuccess, setProfileSuccess] = useState<string | null>(null)
  const [profileLoading, setProfileLoading] = useState(false)

  const [currentPassword, setCurrentPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [newPassword2, setNewPassword2] = useState('')
  const [passwordError, setPasswordError] = useState<string | null>(null)
  const [passwordSuccess, setPasswordSuccess] = useState<string | null>(null)
  const [passwordLoading, setPasswordLoading] = useState(false)

  useEffect(() => {
    if (!user) return
    setFirstName(user.firstName || '')
    setLastName(user.lastName || '')
    setEmail(user.email || '')
  }, [user])

  useEffect(() => {
    setProfileError(null)
    setProfileSuccess(null)
    setCurrentPassword('')
    setNewPassword('')
    setNewPassword2('')
    setPasswordError(null)
    setPasswordSuccess(null)
  }, [user?.id])

  if (!user) return null

  const hasPassword = user.hasPassword
  const busy = profileLoading || passwordLoading

  async function submitProfile(e: FormEvent) {
    e.preventDefault()
    const fn = firstName.trim()
    const ln = lastName.trim()
    const em = email.trim()
    setProfileSuccess(null)

    if (fn.length < 2) {
      setProfileError('نام باید حداقل ۲ کاراکتر باشد.')
      return
    }
    if (ln.length < 2) {
      setProfileError('نام خانوادگی باید حداقل ۲ کاراکتر باشد.')
      return
    }
    if (!isEmailLike(em)) {
      setProfileError('ایمیل نامعتبر است.')
      return
    }

    setProfileLoading(true)
    setProfileError(null)
    try {
      const res = await api.updateProfile({
        firstName: fn,
        lastName: ln,
        email: em || undefined,
      })
      setUser(res.data.user)
      setProfileSuccess(res.message || 'اطلاعات با موفقیت به‌روزرسانی شد.')
    } catch (err) {
      setProfileError(err instanceof AuthApiError ? err.message : 'به‌روزرسانی اطلاعات ناموفق بود.')
    } finally {
      setProfileLoading(false)
    }
  }

  async function submitPassword(e: FormEvent) {
    e.preventDefault()
    setPasswordSuccess(null)

    if (!passwordRulesSatisfied(newPassword)) {
      setPasswordError('رمز عبور شرایط لازم را ندارد.')
      return
    }
    if (newPassword !== newPassword2) {
      setPasswordError('تکرار رمز عبور مطابقت ندارد.')
      return
    }
    if (hasPassword && !currentPassword) {
      setPasswordError('رمز عبور فعلی را وارد کنید.')
      return
    }

    setPasswordLoading(true)
    setPasswordError(null)
    try {
      if (hasPassword) {
        await api.changePassword(currentPassword, newPassword, newPassword2)
      } else {
        await api.setPassword(newPassword, newPassword2)
      }
      const me = await api.me()
      setCurrentPassword('')
      setNewPassword('')
      setNewPassword2('')
      setPasswordSuccess(
        hasPassword ? 'رمز عبور شما با موفقیت تغییر یافت.' : 'رمز عبور شما با موفقیت تعیین شد.',
      )
      setUser(me.data.user)
    } catch (err) {
      setPasswordError(err instanceof AuthApiError ? err.message : 'تغییر رمز عبور ناموفق بود.')
    } finally {
      setPasswordLoading(false)
    }
  }

  return (
    <div className={`auth-card settings-card settings-card--page${busy ? ' is-loading' : ''}`}>
      <div className="auth-card-body settings-body">
        <h1 className="auth-title center">تنظیمات</h1>
        <p className="auth-subtitle center">اطلاعات شخصی و رمز عبور را مدیریت کنید.</p>

        <section className="settings-section">
          <h2 className="settings-section-title">اطلاعات شخصی</h2>
          {profileError && <Alert>{profileError}</Alert>}
          {profileSuccess && <Alert tone="success">{profileSuccess}</Alert>}
          <form className="auth-form" onSubmit={(e) => void submitProfile(e)}>
            <div className="auth-form-row">
              <input
                className="auth-input"
                autoComplete="given-name"
                placeholder="نام"
                value={firstName}
                onChange={(e) => setFirstName(e.target.value)}
                disabled={busy}
              />
              <input
                className="auth-input"
                autoComplete="family-name"
                placeholder="نام خانوادگی"
                value={lastName}
                onChange={(e) => setLastName(e.target.value)}
                disabled={busy}
              />
            </div>
            <input
              className="auth-input"
              type="email"
              inputMode="email"
              autoComplete="email"
              placeholder="ایمیل (اختیاری)"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              disabled={busy}
              dir="ltr"
            />
            <button className="btn-primary" type="submit" disabled={busy}>
              {profileLoading ? '...' : 'به‌روزرسانی اطلاعات'}
            </button>
          </form>
        </section>

        <div className="settings-divider" />

        <section className="settings-section">
          <h2 className="settings-section-title">
            {hasPassword ? 'تغییر رمز عبور' : 'تعیین رمز عبور'}
          </h2>
          {passwordError && <Alert>{passwordError}</Alert>}
          {passwordSuccess && <Alert tone="success">{passwordSuccess}</Alert>}
          <form className="auth-form" onSubmit={(e) => void submitPassword(e)}>
            {hasPassword && (
              <PasswordField
                value={currentPassword}
                onChange={setCurrentPassword}
                placeholder="رمز عبور فعلی"
                autoComplete="current-password"
                disabled={busy}
              />
            )}
            <PasswordField
              value={newPassword}
              onChange={setNewPassword}
              placeholder={hasPassword ? 'رمز عبور جدید' : 'رمز عبور'}
              autoComplete="new-password"
              disabled={busy}
            />
            <PasswordField
              value={newPassword2}
              onChange={setNewPassword2}
              placeholder={hasPassword ? 'تکرار رمز عبور جدید' : 'تکرار رمز عبور'}
              autoComplete="new-password"
              disabled={busy}
            />
            <ul className="password-rules">
              {PASSWORD_RULES.map((rule) => {
                const ok = rule.test(newPassword)
                return (
                  <li key={rule.id} className={ok ? 'ok' : ''}>
                    <span className="rule-dot" aria-hidden="true" />
                    {rule.label}
                  </li>
                )
              })}
            </ul>
            <button className="btn-primary" type="submit" disabled={busy}>
              {passwordLoading ? '...' : hasPassword ? 'تغییر رمز عبور' : 'تعیین رمز عبور'}
            </button>
          </form>
        </section>

        <button type="button" className="btn-settings-cancel" onClick={onCancel} disabled={busy}>
          انصراف
        </button>
      </div>
      {busy && <LoadingOverlay label="لطفاً صبر کنید..." />}
    </div>
  )
}
