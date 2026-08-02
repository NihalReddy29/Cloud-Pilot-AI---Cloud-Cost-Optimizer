import { Badge } from '../ui/Badge'
import { Card, CardHeader } from '../ui/Card'
import { EmptyState } from '../ui/ErrorState'
import { formatCurrency, formatDate } from '../../lib/format'
import type { ForecastPredictionPoint } from '../../types/api'

type ForecastTableProps = {
  rows: ForecastPredictionPoint[]
}

export function ForecastTable({ rows }: ForecastTableProps) {
  return (
    <Card padding={false}>
      <div className="p-5 pb-0">
        <CardHeader
          title="Stored predictions"
          description="Persisted forecast points used in the charts above"
        />
      </div>
      {rows.length === 0 ? (
        <div className="px-5 pb-5">
          <EmptyState
            title="No stored forecasts"
            description="Predictions will appear here after the model runs."
          />
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="border-y border-[var(--color-border)] bg-[color-mix(in_oklab,var(--color-ink)_3%,transparent)] text-xs uppercase tracking-wide text-[var(--color-ink-muted)]">
              <tr>
                <th className="px-5 py-3 font-semibold">Date</th>
                <th className="px-5 py-3 font-semibold">Predicted</th>
                <th className="px-5 py-3 font-semibold">Lower</th>
                <th className="px-5 py-3 font-semibold">Upper</th>
                <th className="px-5 py-3 font-semibold">Horizon</th>
                <th className="px-5 py-3 font-semibold">Currency</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr
                  key={row.id}
                  className="border-b border-[var(--color-border)] last:border-0 hover:bg-[color-mix(in_oklab,var(--color-accent)_4%,transparent)]"
                >
                  <td className="whitespace-nowrap px-5 py-3 font-semibold text-[var(--color-ink)]">
                    {formatDate(row.date)}
                  </td>
                  <td className="whitespace-nowrap px-5 py-3 tabular-nums text-[var(--color-ink)]">
                    {formatCurrency(row.predicted_cost, true)}
                  </td>
                  <td className="whitespace-nowrap px-5 py-3 tabular-nums text-[var(--color-ink-muted)]">
                    {formatCurrency(row.lower_bound, true)}
                  </td>
                  <td className="whitespace-nowrap px-5 py-3 tabular-nums text-[var(--color-ink-muted)]">
                    {formatCurrency(row.upper_bound, true)}
                  </td>
                  <td className="whitespace-nowrap px-5 py-3 text-[var(--color-ink-muted)]">
                    {row.horizon_days}d
                  </td>
                  <td className="px-5 py-3">
                    <Badge tone="accent">{row.currency}</Badge>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </Card>
  )
}
