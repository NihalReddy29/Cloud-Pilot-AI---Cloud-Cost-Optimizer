import { Card } from '../ui/Card'
import { formatCurrency, formatNumber, formatPercent } from '../../lib/format'
import type { RecommendationRow } from '../../types/api'

type SavingsSummaryCardsProps = {
  rows: RecommendationRow[]
  totalMatching: number
}

export function SavingsSummaryCards({ rows, totalMatching }: SavingsSummaryCardsProps) {
  const pending = rows.filter((r) => r.status === 'pending')
  const totalSavings = rows.reduce((sum, r) => sum + (r.estimated_monthly_savings ?? 0), 0)
  const pendingSavings = pending.reduce((sum, r) => sum + (r.estimated_monthly_savings ?? 0), 0)
  const avgConfidence =
    rows.length === 0
      ? null
      : rows.reduce((sum, r) => sum + (r.confidence_score ?? 0), 0) / rows.length
  const currentCost = rows.reduce((sum, r) => sum + (r.current_monthly_cost ?? 0), 0)

  const items = [
    {
      label: 'Potential savings',
      value: formatCurrency(totalSavings, true),
      hint: `Across ${formatNumber(rows.length)} loaded recommendations`,
      accent: 'text-[var(--color-success)]',
    },
    {
      label: 'Pending savings',
      value: formatCurrency(pendingSavings, true),
      hint: `${formatNumber(pending.length)} pending actions`,
      accent: 'text-[var(--color-success)]',
    },
    {
      label: 'Current monthly cost',
      value: formatCurrency(currentCost, true),
      hint: 'Sum of linked resource costs',
    },
    {
      label: 'Avg confidence',
      value: formatPercent(avgConfidence),
      hint: 'Model confidence on loaded set',
    },
    {
      label: 'Matching total',
      value: formatNumber(totalMatching),
      hint: 'Server-side filter count',
    },
  ]

  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
      {items.map((item) => (
        <Card key={item.label}>
          <p className="text-xs font-semibold uppercase tracking-[0.08em] text-[var(--color-ink-muted)]">
            {item.label}
          </p>
          <p
            className={[
              'mt-2 font-[family-name:var(--font-display)] text-2xl font-semibold tracking-tight tabular-nums',
              item.accent ?? 'text-[var(--color-ink)]',
            ].join(' ')}
          >
            {item.value}
          </p>
          <p className="mt-1 text-xs text-[var(--color-ink-muted)]">{item.hint}</p>
        </Card>
      ))}
    </div>
  )
}
