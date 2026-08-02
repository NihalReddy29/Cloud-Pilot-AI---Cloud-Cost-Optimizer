import { Button } from './Button'

type ErrorStateProps = {
  title?: string
  message: string
  onRetry?: () => void
}

export function ErrorState({
  title = 'Unable to load data',
  message,
  onRetry,
}: ErrorStateProps) {
  return (
    <div
      role="alert"
      className="flex flex-col items-start gap-3 rounded-xl border border-rose-200 bg-rose-50/80 p-5 dark:border-rose-900/60 dark:bg-rose-950/30"
    >
      <div>
        <h3 className="font-[family-name:var(--font-display)] text-sm font-semibold text-rose-800 dark:text-rose-300">
          {title}
        </h3>
        <p className="mt-1 text-sm text-rose-700/90 dark:text-rose-200/80">{message}</p>
      </div>
      {onRetry ? (
        <Button variant="secondary" onClick={onRetry}>
          Try again
        </Button>
      ) : null}
    </div>
  )
}

type EmptyStateProps = {
  title: string
  description?: string
}

export function EmptyState({ title, description }: EmptyStateProps) {
  return (
    <div className="flex h-48 flex-col items-center justify-center rounded-lg border border-dashed border-[var(--color-border)] px-4 text-center">
      <p className="text-sm font-semibold text-[var(--color-ink)]">{title}</p>
      {description ? (
        <p className="mt-1 max-w-sm text-sm text-[var(--color-ink-muted)]">{description}</p>
      ) : null}
    </div>
  )
}
