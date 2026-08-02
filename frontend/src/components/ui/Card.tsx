import type { ReactNode } from 'react'

type CardProps = {
  children: ReactNode
  className?: string
  padding?: boolean
}

export function Card({ children, className = '', padding = true }: CardProps) {
  return (
    <section
      className={[
        'rounded-xl border border-[var(--color-border)] bg-[var(--color-surface-elevated)] shadow-[0_1px_0_rgba(15,23,42,0.04)]',
        'dark:shadow-[0_1px_0_rgba(255,255,255,0.04)]',
        padding ? 'p-5' : '',
        className,
      ].join(' ')}
    >
      {children}
    </section>
  )
}

type CardHeaderProps = {
  title: string
  description?: string
  action?: ReactNode
}

export function CardHeader({ title, description, action }: CardHeaderProps) {
  return (
    <div className="mb-4 flex flex-wrap items-start justify-between gap-3">
      <div>
        <h2 className="font-[family-name:var(--font-display)] text-base font-semibold tracking-tight text-[var(--color-ink)]">
          {title}
        </h2>
        {description ? (
          <p className="mt-0.5 text-sm text-[var(--color-ink-muted)]">{description}</p>
        ) : null}
      </div>
      {action}
    </div>
  )
}
