import type { HTMLAttributes, ReactNode } from 'react'

type ToastProps = HTMLAttributes<HTMLDivElement> & {
  children: ReactNode
  variant?: 'info' | 'success' | 'error'
}

const variantClasses: Record<NonNullable<ToastProps['variant']>, string> = {
  info: 'border-blue-200 bg-blue-50 text-blue-900',
  success: 'border-emerald-200 bg-emerald-50 text-emerald-900',
  error: 'border-red-200 bg-red-50 text-red-900',
}

export function Toast({
  children,
  className = '',
  variant = 'info',
  ...props
}: ToastProps) {
  return (
    <div
      className={`rounded-lg border px-4 py-3 text-sm ${variantClasses[variant]} ${className}`}
      role="status"
      aria-live="polite"
      {...props}
    >
      {children}
    </div>
  )
}
