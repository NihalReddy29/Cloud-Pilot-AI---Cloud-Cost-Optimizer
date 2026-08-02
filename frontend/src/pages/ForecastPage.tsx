import { useQueries } from '@tanstack/react-query'
import { useSearchParams } from 'react-router-dom'
import {
  fetchForecastAnalytics,
  fetchForecastEvaluation,
  listForecastModels,
} from '../api/forecast'
import { CombinedTrendChart } from '../components/forecast/CombinedTrendChart'
import { CostBreakdownCharts } from '../components/forecast/CostBreakdownCharts'
import { ForecastTable } from '../components/forecast/ForecastTable'
import { HistoricalCostChart } from '../components/forecast/HistoricalCostChart'
import { ModelPanel } from '../components/forecast/ModelPanel'
import { PredictionChart } from '../components/forecast/PredictionChart'
import { TrendCards } from '../components/forecast/TrendCards'
import { Button } from '../components/ui/Button'
import { ErrorState } from '../components/ui/ErrorState'
import { Select } from '../components/ui/FormControls'
import { ChartSkeleton, KpiSkeleton, TableSkeleton } from '../components/ui/Skeleton'
import { getApiErrorMessage } from '../lib/api'
import { formatDateTime } from '../lib/format'

const WINDOW_OPTIONS = [
  { value: '30', label: '30 days' },
  { value: '60', label: '60 days' },
  { value: '90', label: '90 days' },
  { value: '180', label: '180 days' },
]

export function ForecastPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const days = Number(searchParams.get('days') ?? '90') || 90

  const [analyticsQ, modelsQ, evaluationQ] = useQueries({
    queries: [
      {
        queryKey: ['forecast', 'analytics', days],
        queryFn: () => fetchForecastAnalytics(days),
      },
      {
        queryKey: ['forecast', 'models'],
        queryFn: listForecastModels,
      },
      {
        queryKey: ['forecast', 'evaluation'],
        queryFn: fetchForecastEvaluation,
      },
    ],
  })

  const refetchAll = () => {
    void analyticsQ.refetch()
    void modelsQ.refetch()
    void evaluationQ.refetch()
  }

  const setDays = (value: string) => {
    const next = new URLSearchParams(searchParams)
    next.set('days', value)
    setSearchParams(next, { replace: true })
  }

  if (analyticsQ.isError && !analyticsQ.data) {
    return (
      <div className="mx-auto max-w-lg py-16">
        <ErrorState
          title="Forecast unavailable"
          message={getApiErrorMessage(analyticsQ.error, 'Could not load forecast analytics.')}
          onRetry={refetchAll}
        />
      </div>
    )
  }

  const loading = analyticsQ.isLoading && !analyticsQ.data
  const analytics = analyticsQ.data

  return (
    <div className="mx-auto flex max-w-[1400px] flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-[family-name:var(--font-display)] text-2xl font-semibold tracking-tight text-[var(--color-ink)] sm:text-3xl">
            Forecast
          </h1>
          <p className="mt-1 text-sm text-[var(--color-ink-muted)]">
            Historical spend, predictions, trends, and cost breakdown
            {analytics?.generated_at
              ? ` · Updated ${formatDateTime(analytics.generated_at)}`
              : ''}
          </p>
        </div>
        <div className="flex flex-wrap items-end gap-3">
          <div className="w-40">
            <Select
              label="Lookback"
              options={WINDOW_OPTIONS}
              allowEmpty={false}
              value={String(days)}
              onChange={(e) => setDays(e.target.value)}
            />
          </div>
          <Button
            variant="secondary"
            onClick={refetchAll}
            disabled={analyticsQ.isFetching || modelsQ.isFetching}
          >
            {analyticsQ.isFetching ? 'Refreshing…' : 'Refresh'}
          </Button>
        </div>
      </div>

      {loading ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-6">
            {Array.from({ length: 6 }).map((_, i) => (
              <KpiSkeleton key={i} />
            ))}
          </div>
          <ChartSkeleton />
          <div className="grid gap-4 xl:grid-cols-2">
            <ChartSkeleton />
            <ChartSkeleton />
          </div>
          <div className="grid gap-4 xl:grid-cols-3">
            <ChartSkeleton />
            <ChartSkeleton />
            <ChartSkeleton />
          </div>
          <TableSkeleton />
        </>
      ) : analytics ? (
        <>
          <TrendCards trend={analytics.trend} windowDays={analytics.window_days} />

          <CombinedTrendChart
            historical={analytics.historical}
            predictions={analytics.predictions}
          />

          <div className="grid gap-4 xl:grid-cols-2">
            <HistoricalCostChart
              points={analytics.historical}
              avg7d={analytics.trend.avg_7d}
            />
            <PredictionChart points={analytics.predictions} />
          </div>

          <CostBreakdownCharts
            byType={analytics.breakdown.by_type}
            byRegion={analytics.breakdown.by_region}
            byProvider={analytics.breakdown.by_provider}
          />

          <ForecastTable rows={analytics.predictions} />

          {modelsQ.isError ? (
            <ErrorState
              title="Models unavailable"
              message={getApiErrorMessage(modelsQ.error)}
              onRetry={() => void modelsQ.refetch()}
            />
          ) : (
            <ModelPanel
              models={modelsQ.data ?? []}
              evaluation={evaluationQ.data?.evaluation ?? {}}
              activeVersion={evaluationQ.data?.active_version ?? null}
            />
          )}
        </>
      ) : null}
    </div>
  )
}
