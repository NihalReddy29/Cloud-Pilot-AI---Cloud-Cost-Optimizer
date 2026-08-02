import { Card } from '../ui/Card'
import { formatCurrency, formatDate, formatNumber } from '../../lib/format'
import type { DashboardKpis } from '../../types/api'

type Kpi = {
  key: keyof DashboardKpis | 'savings_rate'
  label: string
  hint: string
  value: string
  accent?: string
}

type KpiCardsProps = {
  kpis: DashboardKpis
}

export function KpiCards({ kpis }: KpiCardsProps) {
  const items: Kpi[] = [
    {
      key: 'estimated_monthly_cost',
      label: 'Monthly cost',
      hint: 'Estimated from inventory',
      value: formatCurrency(kpis.estimated_monthly_cost),
    },
    {
      key: 'potential_monthly_savings',
      label: 'Potential savings',
      hint: 'Pending recommendations',
      value: formatCurrency(kpis.potential_monthly_savings),
      accent: 'text-[var(--color-success)]',
    },
    {
      key: 'open_anomalies',
      label: 'Open anomalies',
      hint: 'Requires attention',
      value: formatNumber(kpis.open_anomalies),
      accent: kpis.open_anomalies > 0 ? 'text-[var(--color-danger)]' : undefined,
    },
    {
      key: 'pending_recommendations',
      label: 'Recommendations',
      hint: 'Pending actions',
      value: formatNumber(kpis.pending_recommendations),
    },
    {
      key: 'resource_count',
      label: 'Resources',
      hint: 'Tracked inventory',
      value: formatNumber(kpis.resource_count),
    },
    {
      key: 'latest_forecast_cost',
      label: 'Next forecast',
      hint: kpis.latest_forecast_date
        ? `For ${formatDate(kpis.latest_forecast_date)}`
        : 'No forecast yet',
      value: formatCurrency(kpis.latest_forecast_cost),
    },
  ]

  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-6">
      {items.map((item) => (
        <Card key={item.key} className="min-w-0">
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
