type Props = {
  size?: number
  label?: string
}

export function LoadingSpinner({ size = 28, label = 'در حال بارگذاری' }: Props) {
  return (
    <span className="loading-spinner" role="status" aria-live="polite" aria-label={label}>
      <svg width={size} height={size} viewBox="0 0 24 24" fill="none" aria-hidden="true">
        <circle
          className="loading-spinner-track"
          cx="12"
          cy="12"
          r="9"
          stroke="currentColor"
          strokeWidth="2.5"
        />
        <path
          className="loading-spinner-arc"
          d="M12 3a9 9 0 0 1 9 9"
          stroke="currentColor"
          strokeWidth="2.5"
          strokeLinecap="round"
        />
      </svg>
    </span>
  )
}

type OverlayProps = {
  label?: string
}

export function LoadingOverlay({ label = 'لطفاً صبر کنید...' }: OverlayProps) {
  return (
    <div className="loading-overlay" aria-busy="true" aria-live="polite">
      <div className="loading-overlay-card">
        <LoadingSpinner size={34} label={label} />
        <p>{label}</p>
      </div>
    </div>
  )
}
