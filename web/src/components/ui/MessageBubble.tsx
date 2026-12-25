import type { HTMLAttributes, ReactNode } from 'react'

type MessageBubbleProps = HTMLAttributes<HTMLDivElement> & {
  sender: 'user' | 'assistant'
  children: ReactNode
}

export function MessageBubble({
  children,
  className = '',
  sender,
  ...props
}: MessageBubbleProps) {
  const isUser = sender === 'user'

  return (
    <div
      className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm ${
        isUser
          ? 'ml-auto bg-blue-600 text-white'
          : 'mr-auto bg-slate-100 text-slate-900'
      } ${className}`}
      {...props}
    >
      {children}
    </div>
  )
}
