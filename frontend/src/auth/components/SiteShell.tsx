import { useEffect, useMemo, useRef, useState, type ReactNode } from 'react'
import { useAuth } from '../context/AuthContext'
import { BrandLogo } from './BrandLogo'

type Props = {
  children?: ReactNode
  authOpen?: boolean
  authPanel?: ReactNode
  variant?: 'home' | 'settings'
  onOpenAuth: () => void
  onOpenSettings: () => void
}

export function SiteShell({
  children,
  authOpen = false,
  authPanel,
  variant = 'home',
  onOpenAuth,
  onOpenSettings,
}: Props) {
  const { status, user, logout, config } = useAuth()
  const [menuOpen, setMenuOpen] = useState(false)
  const menuRef = useRef<HTMLDivElement>(null)
  const authSlotRef = useRef<HTMLDivElement>(null)
  const isSettings = variant === 'settings'

  useEffect(() => {
    if (!menuOpen) return
    function onDoc(e: MouseEvent) {
      if (!menuRef.current?.contains(e.target as Node)) setMenuOpen(false)
    }
    function onKey(e: KeyboardEvent) {
      if (e.key === 'Escape') setMenuOpen(false)
    }
    document.addEventListener('mousedown', onDoc)
    document.addEventListener('keydown', onKey)
    return () => {
      document.removeEventListener('mousedown', onDoc)
      document.removeEventListener('keydown', onKey)
    }
  }, [menuOpen])

  useEffect(() => {
    if (status !== 'authenticated') setMenuOpen(false)
  }, [status])

  const heroUrl = config.brand.heroUrl ?? '/brand/hero.png'
  const initials = useMemo(() => getInitials(user?.fullName || user?.firstName || ''), [user])
  const displayName = user?.fullName?.trim() || 'حساب کاربری'

  return (
    <div
      className={`site-shell${authOpen ? ' auth-open' : ''}${isSettings ? ' settings-mode' : ''}`}
      style={isSettings ? undefined : { backgroundImage: `url(${heroUrl})` }}
    >
      <header className="site-header glass">
        <div className="site-header-inner">
          <BrandLogo size={34} />

          {status === 'loading' && <div className="header-spacer" />}

          {status === 'anonymous' && (
            <div className={`auth-header-slot${authOpen ? ' is-open' : ''}`} ref={authSlotRef}>
              <button
                type="button"
                className={`btn-header-auth${authOpen ? ' is-active' : ''}`}
                aria-expanded={authOpen}
                aria-haspopup="dialog"
                onClick={() => {
                  if (authOpen) return
                  onOpenAuth()
                }}
              >
                ورود / ثبت‌نام
              </button>
              {authOpen && authPanel}
            </div>
          )}

          {status === 'authenticated' && user && (
            <div className={`account-menu${menuOpen ? ' is-open' : ''}`} ref={menuRef}>
              <button
                type="button"
                className="btn-account"
                aria-expanded={menuOpen}
                aria-haspopup="menu"
                onClick={() => setMenuOpen((v) => !v)}
              >
                <span className="account-avatar" aria-hidden="true">
                  {initials}
                </span>
                <span className="account-trigger-text">
                  <span className="account-trigger-name">{displayName}</span>
                  <span className="account-trigger-phone" dir="ltr">
                    {user.phone}
                  </span>
                </span>
                <ChevronIcon open={menuOpen} />
              </button>

              {menuOpen && (
                <div className="account-dropdown" role="menu">
                  <div className="account-panel-head">
                    <span className="account-avatar lg" aria-hidden="true">
                      {initials}
                    </span>
                    <div className="account-panel-meta">
                      <strong>{displayName}</strong>
                      <span className="account-phone" dir="ltr">
                        {formatPhone(user.phone)}
                      </span>
                      {user.email && <span className="account-email">{user.email}</span>}
                    </div>
                  </div>

                  <div className="account-panel-divider" />

                  <button
                    type="button"
                    className="account-action"
                    role="menuitem"
                    onClick={() => {
                      setMenuOpen(false)
                      onOpenSettings()
                    }}
                  >
                    <SettingsIcon />
                    <span>تنظیمات</span>
                  </button>

                  <button
                    type="button"
                    className="account-action danger"
                    role="menuitem"
                    onClick={() => {
                      setMenuOpen(false)
                      void logout()
                    }}
                  >
                    <LogoutIcon />
                    <span>خروج از حساب</span>
                  </button>
                </div>
              )}
            </div>
          )}
        </div>
      </header>

      {authOpen && <div className="auth-header-scrim" aria-hidden="true" />}

      <main className="site-main">{children}</main>
    </div>
  )
}

function getInitials(name: string): string {
  const parts = name.trim().split(/\s+/).filter(Boolean)
  if (parts.length === 0) return '؟'
  if (parts.length === 1) return parts[0].slice(0, 1)
  return `${parts[0].slice(0, 1)}${parts[1].slice(0, 1)}`
}

function formatPhone(phone: string): string {
  const digits = phone.replace(/\D/g, '')
  if (digits.length === 11) {
    return `${digits.slice(0, 4)} ${digits.slice(4, 7)} ${digits.slice(7)}`
  }
  return phone
}

function ChevronIcon({ open }: { open: boolean }) {
  return (
    <svg
      className={`account-chevron${open ? ' open' : ''}`}
      width="14"
      height="14"
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
    >
      <path
        d="M6 9l6 6 6-6"
        stroke="currentColor"
        strokeWidth="1.8"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function SettingsIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M12 15.5a3.5 3.5 0 1 0 0-7 3.5 3.5 0 0 0 0 7Z"
        stroke="currentColor"
        strokeWidth="1.7"
      />
      <path
        d="M19.4 15a1.7 1.7 0 0 0 .3 1.8l.1.1a2 2 0 1 1-2.8 2.8l-.1-.1a1.7 1.7 0 0 0-1.8-.3 1.7 1.7 0 0 0-1 1.5V21a2 2 0 1 1-4 0v-.1a1.7 1.7 0 0 0-1.1-1.5 1.7 1.7 0 0 0-1.8.3l-.1.1a2 2 0 1 1-2.8-2.8l.1-.1a1.7 1.7 0 0 0 .3-1.8 1.7 1.7 0 0 0-1.5-1H3a2 2 0 1 1 0-4h.1a1.7 1.7 0 0 0 1.5-1.1 1.7 1.7 0 0 0-.3-1.8l-.1-.1a2 2 0 1 1 2.8-2.8l.1.1a1.7 1.7 0 0 0 1.8.3H9a1.7 1.7 0 0 0 1-1.5V3a2 2 0 1 1 4 0v.1a1.7 1.7 0 0 0 1 1.5 1.7 1.7 0 0 0 1.8-.3l.1-.1a2 2 0 1 1 2.8 2.8l-.1.1a1.7 1.7 0 0 0-.3 1.8V9c.1.7.7 1.2 1.5 1.3H21a2 2 0 1 1 0 4h-.1a1.7 1.7 0 0 0-1.5 1.1Z"
        stroke="currentColor"
        strokeWidth="1.4"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}

function LogoutIcon() {
  return (
    <svg width="16" height="16" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <path
        d="M10 7V5a2 2 0 0 1 2-2h7a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2h-7a2 2 0 0 1-2-2v-2"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinecap="round"
      />
      <path
        d="M15 12H3m0 0 3-3m-3 3 3 3"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinecap="round"
        strokeLinejoin="round"
      />
    </svg>
  )
}
