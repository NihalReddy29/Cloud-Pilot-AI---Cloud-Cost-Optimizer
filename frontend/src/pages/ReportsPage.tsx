import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import {
  createReportSchedule,
  deleteReportSchedule,
  downloadReportBlob,
  enqueueBatchReports,
  generateReport,
  listReportSchedules,
  listReports,
  runSchedulesNow,
  triggerBrowserDownload,
} from '../api/reports'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card, CardHeader } from '../components/ui/Card'
import { ErrorState, EmptyState } from '../components/ui/ErrorState'
import { Field, Select } from '../components/ui/FormControls'
import { Pagination } from '../components/ui/Pagination'
import { Skeleton, TableSkeleton } from '../components/ui/Skeleton'
import { getApiErrorMessage } from '../lib/api'
import { formatCurrency, formatDate, formatDateTime, titleCase } from '../lib/format'
import type { ReportRow } from '../types/api'

const REPORT_TYPES = [
  { value: 'cost_summary', label: 'Monthly cost summary' },
  { value: 'forecast', label: 'Forecast report' },
  { value: 'recommendations', label: 'Recommendation report' },
  { value: 'anomalies', label: 'Anomaly report' },
  { value: 'executive', label: 'Executive report' },
]

const STATUS_OPTIONS = [
  { value: 'ready', label: 'Ready' },
  { value: 'pending', label: 'Pending' },
  { value: 'failed', label: 'Failed' },
]

function statusTone(status: string): 'success' | 'warning' | 'danger' | 'neutral' {
  if (status === 'ready') return 'success'
  if (status === 'pending') return 'warning'
  if (status === 'failed') return 'danger'
  return 'neutral'
}

function typeLabel(value: string): string {
  return REPORT_TYPES.find((t) => t.value === value)?.label ?? titleCase(value)
}

function kpiValue(summary: Record<string, unknown>, key: string): string {
  const kpis = summary.kpis
  if (!kpis || typeof kpis !== 'object') return '—'
  const raw = (kpis as Record<string, unknown>)[key]
  if (typeof raw === 'number') {
    if (key.includes('cost') || key.includes('savings') || key.includes('predicted')) {
      return formatCurrency(raw, true)
    }
    return String(raw)
  }
  return raw == null ? '—' : String(raw)
}

export function ReportsPage() {
  const queryClient = useQueryClient()
  const [page, setPage] = useState(1)
  const [pageSize, setPageSize] = useState(10)
  const [typeFilter, setTypeFilter] = useState('')
  const [statusFilter, setStatusFilter] = useState('')

  const [genType, setGenType] = useState('cost_summary')
  const [genTitle, setGenTitle] = useState('')
  const [genPdf, setGenPdf] = useState(true)
  const [genCsv, setGenCsv] = useState(true)
  const [periodStart, setPeriodStart] = useState('')
  const [periodEnd, setPeriodEnd] = useState('')

  const [schedName, setSchedName] = useState('Monthly forecast')
  const [schedType, setSchedType] = useState('forecast')
  const [schedCadence, setSchedCadence] = useState<'daily' | 'weekly' | 'monthly'>('monthly')
  const [schedDay, setSchedDay] = useState(1)
  const [actionMessage, setActionMessage] = useState<string | null>(null)

  const listQuery = useQuery({
    queryKey: ['reports', 'list', { page, pageSize, typeFilter, statusFilter }],
    queryFn: () =>
      listReports({
        page,
        page_size: pageSize,
        report_type: typeFilter,
        status: statusFilter,
      }),
  })

  const scheduleQuery = useQuery({
    queryKey: ['reports', 'schedule'],
    queryFn: listReportSchedules,
  })

  const invalidate = async () => {
    await queryClient.invalidateQueries({ queryKey: ['reports'] })
  }

  const generateMutation = useMutation({
    mutationFn: generateReport,
    onSuccess: async (report) => {
      setActionMessage(`Generated “${report.title}” (${report.status})`)
      await invalidate()
    },
  })

  const scheduleMutation = useMutation({
    mutationFn: createReportSchedule,
    onSuccess: async () => {
      setActionMessage('Schedule saved')
      await invalidate()
    },
  })

  const deleteScheduleMutation = useMutation({
    mutationFn: deleteReportSchedule,
    onSuccess: async () => {
      setActionMessage('Schedule deleted')
      await invalidate()
    },
  })

  const onGenerate = () => {
    const formats: Array<'pdf' | 'csv'> = []
    if (genPdf) formats.push('pdf')
    if (genCsv) formats.push('csv')
    if (formats.length === 0) {
      setActionMessage('Select at least one format (PDF or CSV)')
      return
    }
    generateMutation.mutate({
      report_type: genType,
      title: genTitle.trim() || undefined,
      period_start: periodStart || undefined,
      period_end: periodEnd || undefined,
      formats,
    })
  }

  const onDownload = async (report: ReportRow, format: 'pdf' | 'csv') => {
    try {
      const { blob, filename } = await downloadReportBlob(report.id, format)
      triggerBrowserDownload(blob, filename)
      setActionMessage(`Downloaded ${filename}`)
    } catch (error) {
      setActionMessage(getApiErrorMessage(error, 'Download failed'))
    }
  }

  return (
    <div className="mx-auto flex max-w-[1400px] flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-[family-name:var(--font-display)] text-2xl font-semibold tracking-tight text-[var(--color-ink)] sm:text-3xl">
            Reports
          </h1>
          <p className="mt-1 text-sm text-[var(--color-ink-muted)]">
            Generate monthly, forecast, and recommendation reports as PDF or CSV — and schedule them
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button
            variant="secondary"
            onClick={async () => {
              try {
                const res = await enqueueBatchReports()
                setActionMessage(`Batch job queued · ${res.task_id}`)
              } catch (error) {
                setActionMessage(getApiErrorMessage(error))
              }
            }}
          >
            Queue batch
          </Button>
          <Button
            variant="secondary"
            onClick={() => void listQuery.refetch()}
            disabled={listQuery.isFetching}
          >
            Refresh
          </Button>
        </div>
      </div>

      {actionMessage ? (
        <p className="rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-elevated)] px-4 py-2 text-sm text-[var(--color-ink)]">
          {actionMessage}
        </p>
      ) : null}

      <div className="grid gap-4 xl:grid-cols-2">
        <Card>
          <CardHeader
            title="Generate report"
            description="Monthly, forecast, or recommendation packs with PDF/CSV export"
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <Select
              label="Report type"
              options={REPORT_TYPES}
              allowEmpty={false}
              value={genType}
              onChange={(e) => setGenType(e.target.value)}
            />
            <Field label="Title (optional)">
              <input
                className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-2 text-sm"
                value={genTitle}
                onChange={(e) => setGenTitle(e.target.value)}
                placeholder="Auto title if empty"
              />
            </Field>
            <Field label="Period start">
              <input
                type="date"
                className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-2 text-sm"
                value={periodStart}
                onChange={(e) => setPeriodStart(e.target.value)}
              />
            </Field>
            <Field label="Period end">
              <input
                type="date"
                className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-2 text-sm"
                value={periodEnd}
                onChange={(e) => setPeriodEnd(e.target.value)}
              />
            </Field>
          </div>
          <div className="mt-4 flex flex-wrap items-center gap-4">
            <label className="inline-flex items-center gap-2 text-sm text-[var(--color-ink)]">
              <input type="checkbox" checked={genPdf} onChange={(e) => setGenPdf(e.target.checked)} />
              PDF
            </label>
            <label className="inline-flex items-center gap-2 text-sm text-[var(--color-ink)]">
              <input type="checkbox" checked={genCsv} onChange={(e) => setGenCsv(e.target.checked)} />
              CSV
            </label>
            <Button onClick={onGenerate} disabled={generateMutation.isPending}>
              {generateMutation.isPending ? 'Generating…' : 'Generate'}
            </Button>
          </div>
          {generateMutation.isError ? (
            <div className="mt-4">
              <ErrorState
                title="Generation failed"
                message={getApiErrorMessage(generateMutation.error)}
              />
            </div>
          ) : null}
        </Card>

        <Card>
          <CardHeader
            title="Schedule reports"
            description="Daily / weekly / monthly generation (evaluated by Celery Beat)"
            action={
              <Button
                variant="ghost"
                onClick={async () => {
                  try {
                    const res = await runSchedulesNow()
                    setActionMessage(`Schedule run queued · ${res.task_id}`)
                  } catch (error) {
                    setActionMessage(getApiErrorMessage(error))
                  }
                }}
              >
                Run due now
              </Button>
            }
          />
          <div className="grid gap-3 sm:grid-cols-2">
            <Field label="Schedule name" className="sm:col-span-2">
              <input
                className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-2 text-sm"
                value={schedName}
                onChange={(e) => setSchedName(e.target.value)}
              />
            </Field>
            <Select
              label="Report type"
              options={REPORT_TYPES}
              allowEmpty={false}
              value={schedType}
              onChange={(e) => setSchedType(e.target.value)}
            />
            <Select
              label="Cadence"
              options={[
                { value: 'daily', label: 'Daily' },
                { value: 'weekly', label: 'Weekly (Mondays)' },
                { value: 'monthly', label: 'Monthly' },
              ]}
              allowEmpty={false}
              value={schedCadence}
              onChange={(e) =>
                setSchedCadence(e.target.value as 'daily' | 'weekly' | 'monthly')
              }
            />
            <Field label="Day of month">
              <input
                type="number"
                min={1}
                max={28}
                className="w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-2 text-sm"
                value={schedDay}
                onChange={(e) => setSchedDay(Number(e.target.value) || 1)}
                disabled={schedCadence !== 'monthly'}
              />
            </Field>
          </div>
          <div className="mt-4">
            <Button
              onClick={() =>
                scheduleMutation.mutate({
                  name: schedName,
                  report_type: schedType,
                  formats: ['pdf', 'csv'],
                  cadence: schedCadence,
                  day_of_month: schedDay,
                  enabled: true,
                })
              }
              disabled={scheduleMutation.isPending}
            >
              {scheduleMutation.isPending ? 'Saving…' : 'Add schedule'}
            </Button>
          </div>

          <div className="mt-5 space-y-2">
            {scheduleQuery.isLoading ? (
              <Skeleton className="h-20 w-full" />
            ) : (scheduleQuery.data?.schedules.length ?? 0) === 0 ? (
              <EmptyState title="No schedules" description="Create a cadence to automate report packs." />
            ) : (
              scheduleQuery.data?.schedules.map((item) => (
                <div
                  key={item.id}
                  className="flex flex-wrap items-center justify-between gap-2 rounded-lg border border-[var(--color-border)] px-3 py-2"
                >
                  <div>
                    <p className="text-sm font-semibold text-[var(--color-ink)]">{item.name}</p>
                    <p className="text-xs text-[var(--color-ink-muted)]">
                      {typeLabel(item.report_type)} · {item.cadence}
                      {item.cadence === 'monthly' ? ` (day ${item.day_of_month})` : ''} ·{' '}
                      {item.formats.join(', ').toUpperCase()}
                      {item.last_run_at ? ` · last ${formatDateTime(item.last_run_at)}` : ''}
                    </p>
                  </div>
                  <Button
                    variant="ghost"
                    onClick={() => deleteScheduleMutation.mutate(item.id)}
                  >
                    Delete
                  </Button>
                </div>
              ))
            )}
          </div>

          {scheduleQuery.data && Object.keys(scheduleQuery.data.system_jobs).length > 0 ? (
            <div className="mt-4 border-t border-[var(--color-border)] pt-4">
              <p className="text-xs font-semibold uppercase tracking-wide text-[var(--color-ink-muted)]">
                System jobs
              </p>
              <ul className="mt-2 space-y-1 text-xs text-[var(--color-ink-muted)]">
                {Object.entries(scheduleQuery.data.system_jobs).map(([name, job]) => (
                  <li key={name}>
                    {name}: {job.task} · {job.schedule}
                  </li>
                ))}
              </ul>
            </div>
          ) : null}
        </Card>
      </div>

      <Card padding={false}>
        <div className="space-y-4 p-5">
          <CardHeader
            title="Generated reports"
            description="Download PDF or CSV artifacts"
          />
          <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-4">
            <Select
              label="Type"
              options={REPORT_TYPES}
              value={typeFilter}
              onChange={(e) => {
                setTypeFilter(e.target.value)
                setPage(1)
              }}
            />
            <Select
              label="Status"
              options={STATUS_OPTIONS}
              value={statusFilter}
              onChange={(e) => {
                setStatusFilter(e.target.value)
                setPage(1)
              }}
            />
          </div>
        </div>

        {listQuery.isError ? (
          <div className="px-5 pb-5">
            <ErrorState
              title="Failed to load reports"
              message={getApiErrorMessage(listQuery.error)}
              onRetry={() => void listQuery.refetch()}
            />
          </div>
        ) : listQuery.isLoading || !listQuery.data ? (
          <div className="px-5 pb-5">
            <TableSkeleton rows={5} />
          </div>
        ) : listQuery.data.items.length === 0 ? (
          <div className="px-5 pb-5">
            <EmptyState
              title="No reports yet"
              description="Generate a monthly, forecast, or recommendation report to get started."
            />
          </div>
        ) : (
          <>
            <div className="overflow-x-auto">
              <table className="min-w-full text-left text-sm">
                <thead className="border-y border-[var(--color-border)] bg-[color-mix(in_oklab,var(--color-ink)_3%,transparent)] text-xs uppercase tracking-wide text-[var(--color-ink-muted)]">
                  <tr>
                    <th className="px-5 py-3 font-semibold">Report</th>
                    <th className="px-5 py-3 font-semibold">Type</th>
                    <th className="px-5 py-3 font-semibold">Period</th>
                    <th className="px-5 py-3 font-semibold">Status</th>
                    <th className="px-5 py-3 font-semibold">Snapshot</th>
                    <th className="px-5 py-3 font-semibold">Created</th>
                    <th className="px-5 py-3 font-semibold">Download</th>
                  </tr>
                </thead>
                <tbody>
                  {listQuery.data.items.map((row) => (
                    <tr
                      key={row.id}
                      className="border-b border-[var(--color-border)] last:border-0 hover:bg-[color-mix(in_oklab,var(--color-accent)_4%,transparent)]"
                    >
                      <td className="max-w-[16rem] px-5 py-3">
                        <p className="font-semibold text-[var(--color-ink)]">{row.title}</p>
                        {row.error_message ? (
                          <p className="mt-0.5 text-xs text-[var(--color-danger)]">{row.error_message}</p>
                        ) : null}
                      </td>
                      <td className="whitespace-nowrap px-5 py-3 text-[var(--color-ink-muted)]">
                        {typeLabel(row.report_type)}
                      </td>
                      <td className="whitespace-nowrap px-5 py-3 text-[var(--color-ink-muted)]">
                        {formatDate(row.period_start)} → {formatDate(row.period_end)}
                      </td>
                      <td className="px-5 py-3">
                        <Badge tone={statusTone(row.status)}>{titleCase(row.status)}</Badge>
                      </td>
                      <td className="whitespace-nowrap px-5 py-3 text-xs text-[var(--color-ink-muted)]">
                        {row.report_type === 'forecast'
                          ? `Next ${kpiValue(row.summary, 'next_predicted')}`
                          : row.report_type === 'recommendations'
                            ? `Save ${kpiValue(row.summary, 'potential_monthly_savings')}`
                            : `Cost ${kpiValue(row.summary, 'estimated_monthly_cost')}`}
                      </td>
                      <td className="whitespace-nowrap px-5 py-3 text-[var(--color-ink-muted)]">
                        {formatDateTime(row.created_at)}
                      </td>
                      <td className="px-5 py-3">
                        <div className="flex flex-wrap gap-2">
                          <Button
                            variant="secondary"
                            disabled={row.status === 'failed'}
                            onClick={() => void onDownload(row, 'pdf')}
                          >
                            PDF
                          </Button>
                          <Button
                            variant="secondary"
                            disabled={row.status === 'failed'}
                            onClick={() => void onDownload(row, 'csv')}
                          >
                            CSV
                          </Button>
                        </div>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <Pagination
              meta={listQuery.data.meta}
              pageSize={pageSize}
              onPageChange={setPage}
              onPageSizeChange={(size) => {
                setPageSize(size)
                setPage(1)
              }}
            />
          </>
        )}
      </Card>
    </div>
  )
}
