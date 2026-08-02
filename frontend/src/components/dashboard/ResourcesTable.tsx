import { Badge } from '../ui/Badge'
import { Card, CardHeader } from '../ui/Card'
import { EmptyState } from '../ui/ErrorState'
import { formatCurrency, titleCase } from '../../lib/format'
import type { CloudResource } from '../../types/api'

function statusTone(status: string): 'success' | 'warning' | 'neutral' | 'danger' {
  if (status === 'running' || status === 'active') return 'success'
  if (status === 'stopped' || status === 'idle') return 'warning'
  if (status === 'terminated' || status === 'deleted') return 'danger'
  return 'neutral'
}

type ResourcesTableProps = {
  rows: CloudResource[]
}

export function ResourcesTable({ rows }: ResourcesTableProps) {
  return (
    <Card padding={false}>
      <div className="p-5 pb-0">
        <CardHeader
          title="Highest-cost resources"
          description="Inventory ranked by estimated monthly cost"
        />
      </div>
      {rows.length === 0 ? (
        <div className="px-5 pb-5">
          <EmptyState
            title="No resources"
            description="Sync cloud inventory to populate this table."
          />
        </div>
      ) : (
        <div className="overflow-x-auto">
          <table className="min-w-full text-left text-sm">
            <thead className="border-y border-[var(--color-border)] bg-[color-mix(in_oklab,var(--color-ink)_3%,transparent)] text-xs uppercase tracking-wide text-[var(--color-ink-muted)]">
              <tr>
                <th className="px-5 py-3 font-semibold">Resource</th>
                <th className="px-5 py-3 font-semibold">Type</th>
                <th className="px-5 py-3 font-semibold">Region</th>
                <th className="px-5 py-3 font-semibold">Provider</th>
                <th className="px-5 py-3 font-semibold">Status</th>
                <th className="px-5 py-3 font-semibold text-right">Monthly cost</th>
              </tr>
            </thead>
            <tbody>
              {rows.slice(0, 10).map((row) => (
                <tr
                  key={row.id}
                  className="border-b border-[var(--color-border)] last:border-0 hover:bg-[color-mix(in_oklab,var(--color-accent)_4%,transparent)]"
                >
                  <td className="max-w-[18rem] px-5 py-3">
                    <p className="font-semibold text-[var(--color-ink)]">{row.resource_name}</p>
                    <p className="mt-0.5 truncate font-mono text-xs text-[var(--color-ink-muted)]">
                      {row.resource_id}
                    </p>
                  </td>
                  <td className="whitespace-nowrap px-5 py-3 text-[var(--color-ink-muted)]">
                    {titleCase(row.resource_type)}
                  </td>
                  <td className="whitespace-nowrap px-5 py-3 text-[var(--color-ink-muted)]">
                    {row.region}
                  </td>
                  <td className="whitespace-nowrap px-5 py-3 uppercase text-[var(--color-ink-muted)]">
                    {row.provider}
                  </td>
                  <td className="px-5 py-3">
                    <Badge tone={statusTone(row.status)}>{titleCase(row.status)}</Badge>
                  </td>
                  <td className="whitespace-nowrap px-5 py-3 text-right font-semibold tabular-nums text-[var(--color-ink)]">
                    {formatCurrency(row.monthly_cost_estimate, true)}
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
