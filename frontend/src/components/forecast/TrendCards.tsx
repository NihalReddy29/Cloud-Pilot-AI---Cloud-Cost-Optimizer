import { Card } from '../ui/Card'
import { formatCurrency } from '../../lib/format'
import type { ForecastTrend } from '../../types/api'

function pct(value: number | null | undefined): string {
  if (value == null || Number.isNaN(value)) return '—'
  const sign = value > 0 ? '+' : ''
  return `${sign}${value.toFixed(1)}%`
}

type TrendCardsProps = {
  trend: ForecastTrend
  windowDays: number
}

export function TrendCards({ trend, windowDays }: TrendCardsProps) {
  const directionLabel =
    trend.direction === 'up' ? 'Rising' : trend.direction === 'down' ? 'Falling' : 'Stable'

  const items = [
    {
      label: 'Latest actual',
      value: formatCurrency(trend.latest_actual, true),
      hint: `${trend.historical_points} points · ${windowDays}d window`,
    },
    {
      label: '7-day average',
      value: formatCurrency(trend.avg_7d, true),
      hint: `vs prior week ${pct(trend.change_7d_pct)}`,
      accent:
        (trend.change_7d_pct ?? 0) > 0
          ? 'text-[var(--color-danger)]'
          : (trend.change_7d_pct ?? 0) < 0
            ? 'text-[var(--color-success)]'
            : undefined,
    },
    {
      label: '30-day average',
      value: formatCurrency(trend.avg_30d, true),
      hint: `Volatility ${trend.volatility_30d == null ? '—' : formatCurrency(trend.volatility_30d, true)}`,
    },
    {
      label: 'Trend',
      value: directionLabel,
      hint:
        trend.slope_per_day == null
          ? 'Insufficient history'
          : `${trend.slope_per_day >= 0 ? '+' : ''}${formatCurrency(trend.slope_per_day, true)}/day`,
      accent:
        trend.direction === 'up'
          ? 'text-[var(--color-danger)]'
          : trend.direction === 'down'
            ? 'text-[var(--color-success)]'
            : undefined,
    },
    {
      label: 'Next predicted',
      value: formatCurrency(trend.next_predicted, true),
      hint: `vs 7d avg ${pct(trend.forecast_vs_7d_avg_pct)}`,
    },
    {
      label: 'Predictions',
      value: String(trend.prediction_points),
      hint: 'Stored forecast points',
    },
  ]

  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-6">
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
