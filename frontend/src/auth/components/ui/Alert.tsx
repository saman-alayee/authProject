type Props = {
  tone?: 'error' | 'info' | 'success'
  children: string
}

export function Alert({ tone = 'error', children }: Props) {
  return <div className={`auth-alert ${tone}`}>{children}</div>
}
