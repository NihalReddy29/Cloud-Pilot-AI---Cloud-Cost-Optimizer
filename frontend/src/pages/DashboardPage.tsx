import { useQueries } from '@tanstack/react-query'
import {
  fetchAnomalies,
  fetchDashboardSummary,
  fetchForecasts,
  fetchRecommendations,
  fetchResources,
} from '../api/dashboard'
import { AnomaliesTable } from '../components/dashboard/AnomaliesTable'
import { CostByTypeChart } from '../components/dashboard/CostByTypeChart'
import { ForecastChart } from '../components/dashboard/ForecastChart'
import { KpiCards } from '../components/dashboard/KpiCards'
import { RecommendationsTable } from '../components/dashboard/RecommendationsTable'
import { ResourcesTable } from '../components/dashboard/ResourcesTable'
import { S3BucketsPanel } from '../components/dashboard/S3BucketsPanel'
import { Button } from '../components/ui/Button'
import { ErrorState } from '../components/ui/ErrorState'
import { ChartSkeleton, KpiSkeleton, TableSkeleton } from '../components/ui/Skeleton'
import { getApiErrorMessage } from '../lib/api'
import { formatDateTime } from '../lib/format'

export function DashboardPage() {
  const results = useQueries({
    queries: [
      {
        queryKey: ['dashboard', 'summary'],
        queryFn: fetchDashboardSummary,
      },
      {
        queryKey: ['dashboard', 'resources'],
        queryFn: () => fetchResources(50),
      },
      {
        queryKey: ['dashboard', 'forecasts'],
        queryFn: () => fetchForecasts(30),
      },
      {
        queryKey: ['dashboard', 'recommendations'],
        queryFn: () => fetchRecommendations(8),
      },
      {
        queryKey: ['dashboard', 'anomalies'],
        queryFn: () => fetchAnomalies(8),
      },
    ],
  })

  const [summaryQ, resourcesQ, forecastsQ, recommendationsQ, anomaliesQ] = results
  const isInitialLoading = results.some((q) => q.isLoading && !q.data)
  const hardFail = summaryQ.isError && !summaryQ.data

  const refetchAll = () => {
    for (const q of results) void q.refetch()
  }

  if (hardFail) {
    return (
      <div className="mx-auto max-w-lg py-16">
        <ErrorState
          title="Dashboard unavailable"
          message={getApiErrorMessage(summaryQ.error, 'Could not load dashboard summary.')}
          onRetry={refetchAll}
        />
      </div>
    )
  }

  return (
    <div className="mx-auto flex max-w-[1400px] flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-[family-name:var(--font-display)] text-2xl font-semibold tracking-tight text-[var(--color-ink)] sm:text-3xl">
            Dashboard
          </h1>
          <p className="mt-1 text-sm text-[var(--color-ink-muted)]">
            Organization spend, forecasts, and optimization signals
            {summaryQ.data?.generated_at
              ? ` · Updated ${formatDateTime(summaryQ.data.generated_at)}`
              : ''}
            {summaryQ.data?.cache_hit ? ' · cached' : ''}
          </p>
        </div>
        <Button variant="secondary" onClick={refetchAll} disabled={results.some((q) => q.isFetching)}>
          {results.some((q) => q.isFetching) ? 'Refreshing…' : 'Refresh'}
        </Button>
      </div>

      {summaryQ.data &&
      summaryQ.data.kpis.resource_count === 0 &&
      summaryQ.data.kpis.pending_recommendations === 0 ? (
        <div className="rounded-xl border border-[var(--color-border)] bg-[var(--color-accent-soft)] px-4 py-3 text-sm text-[var(--color-ink)]">
          <p className="font-semibold text-[var(--color-accent)]">Your workspace is empty</p>
          <p className="mt-1 text-[var(--color-ink-muted)]">
            KPIs show zero until cloud inventory is synced or you run ML with sample data in{' '}
            <a
              className="font-semibold text-[var(--color-accent)] underline"
              href="http://localhost:8001/docs"
              target="_blank"
              rel="noreferrer"
            >
              API docs
            </a>
            . This is expected for a new account.
          </p>
        </div>
      ) : null}

      {isInitialLoading ? (
        <>
          <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3 2xl:grid-cols-6">
            {Array.from({ length: 6 }).map((_, i) => (
              <KpiSkeleton key={i} />
            ))}
          </div>
          <div className="grid gap-4 xl:grid-cols-2">
            <ChartSkeleton />
            <ChartSkeleton />
          </div>
          <div className="grid gap-4 xl:grid-cols-2">
            <TableSkeleton />
            <TableSkeleton />
          </div>
          <TableSkeleton rows={6} />
        </>
      ) : (
        <>
          {summaryQ.data ? <KpiCards kpis={summaryQ.data.kpis} /> : null}

          <div className="grid gap-4 xl:grid-cols-2">
            {forecastsQ.isError ? (
              <ErrorState
                title="Forecast chart failed"
                message={getApiErrorMessage(forecastsQ.error)}
                onRetry={() => void forecastsQ.refetch()}
              />
            ) : (
              <ForecastChart forecasts={forecastsQ.data?.items ?? []} />
            )}
            {resourcesQ.isError ? (
              <ErrorState
                title="Cost breakdown failed"
                message={getApiErrorMessage(resourcesQ.error)}
                onRetry={() => void resourcesQ.refetch()}
              />
            ) : (
              <CostByTypeChart resources={resourcesQ.data?.items ?? []} />
            )}
          </div>

          <div className="grid gap-4 xl:grid-cols-2">
            {recommendationsQ.isError ? (
              <ErrorState
                title="Recommendations failed"
                message={getApiErrorMessage(recommendationsQ.error)}
                onRetry={() => void recommendationsQ.refetch()}
              />
            ) : (
              <RecommendationsTable rows={recommendationsQ.data?.items ?? []} />
            )}
            {anomaliesQ.isError ? (
              <ErrorState
                title="Anomalies failed"
                message={getApiErrorMessage(anomaliesQ.error)}
                onRetry={() => void anomaliesQ.refetch()}
              />
            ) : (
              <AnomaliesTable rows={anomaliesQ.data?.items ?? []} />
            )}
          </div>

          {resourcesQ.isError ? (
            <ErrorState
              title="Resources table failed"
              message={getApiErrorMessage(resourcesQ.error)}
              onRetry={() => void resourcesQ.refetch()}
            />
          ) : (
            <ResourcesTable rows={resourcesQ.data?.items ?? []} />
          )}

          {/* ── Live S3 Bucket Panel ── */}
          <S3BucketsPanel />
        </>
      )}
    </div>
  )
}
