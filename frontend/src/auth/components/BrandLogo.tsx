type Props = {
  className?: string
  size?: number
}

export function BrandLogo({ className = 'brand-logo', size = 40 }: Props) {
  return (
    <svg
      className={className}
      width={size}
      height={size}
      viewBox="0 0 48 48"
      fill="none"
      aria-hidden="true"
    >
      <path d="M18 8L30 20L18 32L6 20L18 8Z" fill="#3B82F6" />
      <path d="M30 16L42 28L30 40L18 28L30 16Z" fill="#7DD3FC" />
    </svg>
  )
}
