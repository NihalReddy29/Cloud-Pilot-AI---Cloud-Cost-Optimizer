import { Card } from '../components/ui/Card'

type PlaceholderPageProps = {
  title: string
  description: string
}

export function PlaceholderPage({ title, description }: PlaceholderPageProps) {
  return (
    <div className="mx-auto max-w-[1400px]">
      <h1 className="font-[family-name:var(--font-display)] text-2xl font-semibold tracking-tight text-[var(--color-ink)]">
        {title}
      </h1>
      <p className="mt-1 text-sm text-[var(--color-ink-muted)]">{description}</p>
      <Card className="mt-6">
        <p className="text-sm text-[var(--color-ink-muted)]">
          This section is wired in navigation and will expand next. Use the Dashboard for live
          KPIs, charts, and tables.
        </p>
      </Card>
    </div>
  )
}
