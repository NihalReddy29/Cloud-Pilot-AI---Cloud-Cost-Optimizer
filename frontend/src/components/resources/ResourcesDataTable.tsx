import { Link } from 'react-router-dom'
import { Badge } from '../ui/Badge'
import { Pagination } from '../ui/Pagination'
import { formatCurrency, titleCase } from '../../lib/format'
import type { CloudResource, PageMeta } from '../../types/api'

type Column = {
  key: string
  label: string
  sortable?: boolean
  align?: 'left' | 'right'
}

const COLUMNS: Column[] = [
  { key: 'resource_name', label: 'Resource', sortable: true },
  { key: 'resource_type', label: 'Type', sortable: true },
  { key: 'region', label: 'Region', sortable: true },
  { key: 'provider', label: 'Provider' },
  { key: 'status', label: 'Status', sortable: true },
  { key: 'monthly_cost_estimate', label: 'Monthly cost', sortable: true, align: 'right' },
]

function statusTone(status: string): 'success' | 'warning' | 'neutral' | 'danger' {
  if (status === 'running' || status === 'active') return 'success'
  if (status === 'stopped' || status === 'idle') return 'warning'
  if (status === 'terminated' || status === 'deleted') return 'danger'
  return 'neutral'
}

type ResourcesDataTableProps = {
  rows: CloudResource[]
  meta: PageMeta
  sortBy: string
  sortOrder: 'asc' | 'desc'
  onSort: (sortBy: string) => void
  onPageChange: (page: number) => void
  pageSize: number
  onPageSizeChange: (size: number) => void
}

export function ResourcesDataTable({
  rows,
  meta,
  sortBy,
  sortOrder,
  onSort,
  onPageChange,
  pageSize,
  onPageSizeChange,
}: ResourcesDataTableProps) {
  return (
    <div>
      <div className="overflow-x-auto">
        <table className="min-w-full text-left text-sm">
          <thead className="border-y border-[var(--color-border)] bg-[color-mix(in_oklab,var(--color-ink)_3%,transparent)] text-xs uppercase tracking-wide text-[var(--color-ink-muted)]">
            <tr>
              {COLUMNS.map((col) => {
                const active = sortBy === col.key
                const align = col.align === 'right' ? 'text-right' : ''
                return (
                  <th key={col.key} className={`px-5 py-3 font-semibold ${align}`}>
                    {col.sortable ? (
                      <button
                        type="button"
                        className="inline-flex items-center gap-1 hover:text-[var(--color-ink)]"
                        onClick={() => onSort(col.key)}
                      >
                        {col.label}
                        <span className="tabular-nums text-[10px]" aria-hidden>
                          {active ? (sortOrder === 'asc' ? '↑' : '↓') : '↕'}
                        </span>
                      </button>
                    ) : (
                      col.label
                    )}
                  </th>
                )
              })}
            </tr>
          </thead>
          <tbody>
            {rows.length === 0 ? (
              <tr>
                <td colSpan={6} className="px-5 py-12 text-center text-[var(--color-ink-muted)]">
                  No resources match the current filters.
                </td>
              </tr>
            ) : (
              rows.map((row) => (
                <tr
                  key={row.id}
                  className="border-b border-[var(--color-border)] last:border-0 hover:bg-[color-mix(in_oklab,var(--color-accent)_4%,transparent)]"
                >
                  <td className="max-w-[18rem] px-5 py-3">
                    <Link
                      to={`/resources/${row.id}`}
                      className="font-semibold text-[var(--color-accent)] hover:underline"
                    >
                      {row.resource_name}
                    </Link>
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
              ))
            )}
          </tbody>
        </table>
      </div>
      <Pagination
        meta={meta}
        onPageChange={onPageChange}
        pageSize={pageSize}
        onPageSizeChange={onPageSizeChange}
      />
    </div>
  )
}
