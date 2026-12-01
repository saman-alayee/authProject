import { useEffect } from 'react'
import { createPortal } from 'react-dom'

export type ToastTone = 'success' | 'info' | 'error'

export type ToastState = {
  id: number
  message: string
  tone?: ToastTone
}

type Props = {
  toast: ToastState | null
  onClose: () => void
  durationMs?: number
}

export function Toast({ toast, onClose, durationMs = 20_000 }: Props) {
  useEffect(() => {
    if (!toast) return
    const timer = window.setTimeout(() => {
      onClose()
    }, durationMs)
    return () => window.clearTimeout(timer)
  }, [toast?.id, durationMs, onClose])

  if (!toast) return null

  const tone = toast.tone ?? 'success'

  return createPortal(
    <div className="toast-viewport" aria-live="polite">
      <div className={`toast toast-${tone}`} role="status">
        {tone === 'success' && <SuccessIcon />}
        <p>{toast.message}</p>
        <button
          type="button"
          className="toast-close"
          aria-label="بستن"
          onClick={(e) => {
            e.preventDefault()
            e.stopPropagation()
            onClose()
          }}
        >
          ×
        </button>
      </div>
    </div>,
    document.body,
  )
}

function SuccessIcon() {
  return (
    <span className="toast-icon" aria-hidden="true">
      <svg width="18" height="18" viewBox="0 0 24 24" fill="none">
        <circle cx="12" cy="12" r="9" stroke="currentColor" strokeWidth="1.8" />
        <path
          d="M8 12.5l2.5 2.5L16 9.5"
          stroke="currentColor"
          strokeWidth="1.8"
          strokeLinecap="round"
          strokeLinejoin="round"
        />
      </svg>
    </span>
  )
}
