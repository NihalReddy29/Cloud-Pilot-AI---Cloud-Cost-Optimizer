import { useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { fetchAnomalies } from '../api/dashboard'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card, CardHeader } from '../components/ui/Card'
import { ErrorState, EmptyState } from '../components/ui/ErrorState'
import { SearchInput, Select } from '../components/ui/FormControls'
import { TableSkeleton } from '../components/ui/Skeleton'
import { getApiErrorMessage } from '../lib/api'
import { formatCurrency, formatDateTime, titleCase } from '../lib/format'
import type { AnomalyRow } from '../types/api'

function severityTone(severity: string): 'neutral' | 'warning' | 'danger' {
  if (severity === 'critical' || severity === 'high') return 'danger'
  if (severity === 'medium') return 'warning'
  return 'neutral'
}

export function AnomaliesPage() {
  const [search, setSearch] = useState('')
  const [severityFilter, setSeverityFilter] = useState('')
  const [statusFilter, setStatusFilter] = useState('')

  const anomaliesQuery = useQuery({
    queryKey: ['anomalies', 'page-list'],
    queryFn: () => fetchAnomalies(50),
  })

  const rawRows: AnomalyRow[] = anomaliesQuery.data?.items ?? []

  const filteredRows = rawRows.filter((row) => {
    if (severityFilter && row.severity.toLowerCase() !== severityFilter.toLowerCase()) return false
    if (statusFilter && row.status.toLowerCase() !== statusFilter.toLowerCase()) return false
    if (search) {
      const q = search.toLowerCase()
      const titleMatch = row.title.toLowerCase().includes(q)
      const msgMatch = row.message?.toLowerCase().includes(q) ?? false
      if (!titleMatch && !msgMatch) return false
    }
    return true
  })

  const totalAnomalies = rawRows.length
  const openCount = rawRows.filter((r) => r.status.toLowerCase() === 'open').length
  const criticalCount = rawRows.filter(
    (r) => r.severity.toLowerCase() === 'critical' || r.severity.toLowerCase() === 'high'
  ).length
  const totalValueImpact = rawRows.reduce((acc, r) => acc + (r.metric_value ?? 0), 0)

  return (
    <div className="mx-auto flex max-w-[1400px] flex-col gap-6">
      {/* Header */}
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-[family-name:var(--font-display)] text-2xl font-semibold tracking-tight text-[var(--color-ink)] sm:text-3xl">
            Anomalies & Alert Investigation
          </h1>
          <p className="mt-1 text-sm text-[var(--color-ink-muted)]">
            AI-driven spend spike detection and CloudWatch resource anomaly insights
          </p>
        </div>
        <Button
          variant="secondary"
          onClick={() => void anomaliesQuery.refetch()}
          disabled={anomaliesQuery.isFetching}
        >
          {anomaliesQuery.isFetching ? 'Scanning…' : 'Refresh Alerts'}
        </Button>
      </div>

      {/* KPI Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card>
          <p className="text-xs font-medium uppercase tracking-wider text-[var(--color-ink-muted)]">
            Total Detected
          </p>
          <p className="mt-2 text-2xl font-bold text-[var(--color-ink)]">{totalAnomalies}</p>
          <p className="mt-1 text-xs text-[var(--color-ink-muted)]">All time metric alerts</p>
        </Card>
        <Card>
          <p className="text-xs font-medium uppercase tracking-wider text-[var(--color-ink-muted)]">
            Active / Open
          </p>
          <p className="mt-2 text-2xl font-bold text-amber-500">{openCount}</p>
          <p className="mt-1 text-xs text-[var(--color-ink-muted)]">Requires review</p>
        </Card>
        <Card>
          <p className="text-xs font-medium uppercase tracking-wider text-[var(--color-ink-muted)]">
            High / Critical
          </p>
          <p className="mt-2 text-2xl font-bold text-rose-500">{criticalCount}</p>
          <p className="mt-1 text-xs text-[var(--color-ink-muted)]">Severe variance alerts</p>
        </Card>
        <Card>
          <p className="text-xs font-medium uppercase tracking-wider text-[var(--color-ink-muted)]">
            Metric Value Sum
          </p>
          <p className="mt-2 text-2xl font-bold text-[var(--color-accent)]">
            {formatCurrency(totalValueImpact)}
          </p>
          <p className="mt-1 text-xs text-[var(--color-ink-muted)]">Combined metric impact</p>
        </Card>
      </div>

      {/* Main Content */}
      <Card padding={false}>
        <div className="space-y-4 p-5">
          <CardHeader
            title="Alert Feed"
            description="Filter and investigate abnormal spending spikes and CloudWatch metric variances"
          />

          <div className="grid gap-3 md:grid-cols-3">
            <SearchInput
              placeholder="Search alert title or message"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
            <Select
              label="Severity"
              options={[
                { value: '', label: 'All Severities' },
                { value: 'critical', label: 'Critical' },
                { value: 'high', label: 'High' },
                { value: 'medium', label: 'Medium' },
                { value: 'low', label: 'Low' },
              ]}
              value={severityFilter}
              onChange={(e) => setSeverityFilter(e.target.value)}
            />
            <Select
              label="Status"
              options={[
                { value: '', label: 'All Statuses' },
                { value: 'open', label: 'Open' },
                { value: 'acknowledged', label: 'Acknowledged' },
                { value: 'resolved', label: 'Resolved' },
              ]}
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
            />
          </div>
        </div>

        {anomaliesQuery.isError ? (
          <div className="px-5 pb-5">
            <ErrorState
              title="Anomalies unavailable"
              message={getApiErrorMessage(anomaliesQuery.error)}
              onRetry={() => void anomaliesQuery.refetch()}
            />
          </div>
        ) : anomaliesQuery.isLoading ? (
          <div className="px-5 pb-5">
            <TableSkeleton rows={6} />
          </div>
        ) : filteredRows.length === 0 ? (
          <div className="px-5 pb-5">
            <EmptyState
              title="No matching anomalies"
              description="Adjust your search filters or scan for new spend alerts."
            />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="border-y border-[var(--color-border)] bg-[color-mix(in_oklab,var(--color-ink)_3%,transparent)] text-xs uppercase tracking-wide text-[var(--color-ink-muted)]">
                <tr>
                  <th className="px-5 py-3 font-semibold">Alert Details</th>
                  <th className="px-5 py-3 font-semibold">Severity</th>
                  <th className="px-5 py-3 font-semibold">Detected Metric</th>
                  <th className="px-5 py-3 font-semibold">Threshold</th>
                  <th className="px-5 py-3 font-semibold">Status</th>
                  <th className="px-5 py-3 font-semibold">Detected At</th>
                </tr>
              </thead>
              <tbody>
                {filteredRows.map((row) => (
                  <tr
                    key={row.id}
                    className="border-b border-[var(--color-border)] last:border-0 hover:bg-[color-mix(in_oklab,var(--color-accent)_4%,transparent)]"
                  >
                    <td className="max-w-[20rem] px-5 py-4">
                      <p className="font-semibold text-[var(--color-ink)]">{row.title}</p>
                      {row.message ? (
                        <p className="mt-1 text-xs text-[var(--color-ink-muted)]">
                          {row.message}
                        </p>
                      ) : null}
                    </td>
                    <td className="whitespace-nowrap px-5 py-4">
                      <Badge tone={severityTone(row.severity)}>{titleCase(row.severity)}</Badge>
                    </td>
                    <td className="whitespace-nowrap px-5 py-4 font-mono font-semibold text-[var(--color-ink)]">
                      {formatCurrency(row.metric_value, true)}
                    </td>
                    <td className="whitespace-nowrap px-5 py-4 font-mono text-[var(--color-ink-muted)]">
                      {formatCurrency(row.threshold_value, true)}
                    </td>
                    <td className="whitespace-nowrap px-5 py-4">
                      <span className="inline-flex items-center rounded-full bg-amber-500/10 px-2.5 py-0.5 text-xs font-semibold text-amber-600 dark:text-amber-400">
                        {titleCase(row.status)}
                      </span>
                    </td>
                    <td className="whitespace-nowrap px-5 py-4 text-xs text-[var(--color-ink-muted)]">
                      {formatDateTime(row.created_at)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  )
}
