import { Badge } from '../ui/Badge'
import { Card, CardHeader } from '../ui/Card'
import { EmptyState } from '../ui/ErrorState'
import { formatCurrency, formatDateTime, titleCase } from '../../lib/format'
import type { AnomalyRow } from '../../types/api'

function severityTone(severity: string): 'neutral' | 'warning' | 'danger' {
  if (severity === 'critical' || severity === 'high') return 'danger'
  if (severity === 'medium') return 'warning'
  return 'neutral'
}

type AnomaliesTableProps = {
  rows: AnomalyRow[]
}

export function AnomaliesTable({ rows }: AnomaliesTableProps) {
  return (
    <Card padding={false}>
      <div className="p-5 pb-0">
        <CardHeader title="Recent anomalies" description="Latest Isolation Forest alerts" />
      </div>
      {rows.length === 0 ? (
        <div className="px-5 pb-5">
          <EmptyState
            title="No anomalies"
            description="Cost patterns look healthy, or detection has not run yet."
          />
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="border-y border-[var(--color-border)] bg-[color-mix(in_oklab,var(--color-ink)_3%,transparent)] text-xs uppercase tracking-wide text-[var(--color-ink-muted)]">
              <tr>
                <th className="px-5 py-3 font-semibold">Alert</th>
                <th className="px-5 py-3 font-semibold">Severity</th>
                <th className="px-5 py-3 font-semibold">Metric</th>
                <th className="px-5 py-3 font-semibold">Status</th>
                <th className="px-5 py-3 font-semibold">Detected</th>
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
                    {row.message ? (
                      <p className="mt-0.5 line-clamp-1 text-xs text-[var(--color-ink-muted)]">
                        {row.message}
                      </p>
                    ) : null}
                  </td>
                  <td className="px-5 py-3">
                    <Badge tone={severityTone(row.severity)}>{titleCase(row.severity)}</Badge>
                  </td>
                  <td className="whitespace-nowrap px-5 py-3 tabular-nums text-[var(--color-ink)]">
                    {formatCurrency(row.metric_value, true)}
                  </td>
                  <td className="whitespace-nowrap px-5 py-3 text-[var(--color-ink-muted)]">
                    {titleCase(row.status)}
                  </td>
                  <td className="whitespace-nowrap px-5 py-3 text-[var(--color-ink-muted)]">
                    {formatDateTime(row.created_at)}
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
