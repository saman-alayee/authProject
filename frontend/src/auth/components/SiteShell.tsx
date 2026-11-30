import { useEffect, useRef, useState, type ReactNode } from 'react'
import { useAuth } from '../context/AuthContext'
import { BrandLogo } from './BrandLogo'

type Props = {
  children?: ReactNode
  authOpen?: boolean
  onOpenAuth: () => void
}

export function SiteShell({ children, authOpen = false, onOpenAuth }: Props) {
  const { status, user, logout, config } = useAuth()
  const [menuOpen, setMenuOpen] = useState(false)
  const menuRef = useRef<HTMLDivElement>(null)

  useEffect(() => {
    if (!menuOpen) return
    function onDoc(e: MouseEvent) {
      if (!menuRef.current?.contains(e.target as Node)) setMenuOpen(false)
    }
    document.addEventListener('mousedown', onDoc)
    return () => document.removeEventListener('mousedown', onDoc)
  }, [menuOpen])

  useEffect(() => {
    if (status !== 'authenticated') setMenuOpen(false)
  }, [status])

  const heroUrl = config.brand.heroUrl ?? '/brand/hero.png'

  return (
    <div
      className={`site-shell${authOpen ? ' auth-mode' : ''}`}
      style={authOpen ? undefined : { backgroundImage: `url(${heroUrl})` }}
    >
      <header className="site-header glass">
        <div className="site-header-inner">
          <BrandLogo size={34} />

          {status === 'loading' && <div className="header-spacer" />}

          {status === 'anonymous' && !authOpen && (
            <button type="button" className="btn-header-auth" onClick={onOpenAuth}>
              ورود / ثبت‌نام
            </button>
          )}

          {status === 'authenticated' && user && user.profileCompleted && (
            <div className="account-menu" ref={menuRef}>
              <button
                type="button"
                className="btn-account"
                aria-expanded={menuOpen}
                onClick={() => setMenuOpen((v) => !v)}
              >
                <UserIcon />
                <span>{user.fullName || 'حساب کاربری'}</span>
                <ChevronIcon open={menuOpen} />
              </button>
              {menuOpen && (
                <div className="account-dropdown">
                  <div className="account-meta">
                    <strong>{user.fullName || 'کاربر'}</strong>
                    <span dir="ltr">{user.phone}</span>
                  </div>
                  <button
                    type="button"
                    className="btn-logout"
                    onClick={() => {
                      setMenuOpen(false)
                      void logout()
                    }}
                  >
                    <LogoutIcon />
                    خروج
                  </button>
                </div>
              )}
            </div>
          )}

        </div>
      </header>

      <main className="site-main">{children}</main>
    </div>
  )
}

function UserIcon() {
  return (
    <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden="true">
      <circle cx="12" cy="8" r="3.5" stroke="currentColor" strokeWidth="1.7" />
      <path
        d="M5 19c1.8-3.2 4-4.8 7-4.8s5.2 1.6 7 4.8"
        stroke="currentColor"
        strokeWidth="1.7"
        strokeLinecap="round"
      />
    </svg>
  )
}

function ChevronIcon({ open }: { open: boolean }) {
  return (
    <svg
      width="14"
      height="14"
      viewBox="0 0 24 24"
      fill="none"
      aria-hidden="true"
      style={{ transform: open ? 'rotate(180deg)' : undefined }}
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
