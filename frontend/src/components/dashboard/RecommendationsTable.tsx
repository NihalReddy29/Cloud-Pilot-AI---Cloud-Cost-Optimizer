import { Badge } from '../ui/Badge'
import { Card, CardHeader } from '../ui/Card'
import { EmptyState } from '../ui/ErrorState'
import { formatCurrency, formatPercent, titleCase } from '../../lib/format'
import type { RecommendationRow } from '../../types/api'

function statusTone(status: string): 'neutral' | 'success' | 'warning' | 'accent' {
  if (status === 'applied' || status === 'accepted') return 'success'
  if (status === 'pending') return 'warning'
  if (status === 'dismissed' || status === 'rejected') return 'neutral'
  return 'accent'
}

type RecommendationsTableProps = {
  rows: RecommendationRow[]
}

export function RecommendationsTable({ rows }: RecommendationsTableProps) {
  return (
    <Card padding={false}>
      <div className="p-5 pb-0">
        <CardHeader
          title="Top recommendations"
          description="Highest estimated monthly savings"
        />
      </div>
      {rows.length === 0 ? (
        <div className="px-5 pb-5">
          <EmptyState
            title="No recommendations"
            description="Run the recommendation model to surface savings actions."
          />
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="border-y border-[var(--color-border)] bg-[color-mix(in_oklab,var(--color-ink)_3%,transparent)] text-xs uppercase tracking-wide text-[var(--color-ink-muted)]">
              <tr>
                <th className="px-5 py-3 font-semibold">Recommendation</th>
                <th className="px-5 py-3 font-semibold">Category</th>
                <th className="px-5 py-3 font-semibold">Savings</th>
                <th className="px-5 py-3 font-semibold">Confidence</th>
                <th className="px-5 py-3 font-semibold">Status</th>
              </tr>
            </thead>
            <tbody>
              {rows.map((row) => (
                <tr
                  key={row.id}
                  className="border-b border-[var(--color-border)] last:border-0 hover:bg-[color-mix(in_oklab,var(--color-accent)_4%,transparent)]"
                >
                  <td className="max-w-[16rem] px-5 py-3">
                    <p className="font-semibold text-[var(--color-ink)]">{row.title}</p>
                    {row.description ? (
                      <p className="mt-0.5 line-clamp-1 text-xs text-[var(--color-ink-muted)]">
                        {row.description}
                      </p>
                    ) : null}
                  </td>
                  <td className="whitespace-nowrap px-5 py-3 text-[var(--color-ink-muted)]">
                    {titleCase(row.category)}
                  </td>
                  <td className="whitespace-nowrap px-5 py-3 font-semibold tabular-nums text-[var(--color-success)]">
                    {formatCurrency(row.estimated_monthly_savings, true)}
                  </td>
                  <td className="whitespace-nowrap px-5 py-3 tabular-nums text-[var(--color-ink)]">
                    {formatPercent(row.confidence_score)}
                  </td>
                  <td className="px-5 py-3">
                    <Badge tone={statusTone(row.status)}>{titleCase(row.status)}</Badge>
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
