import { useQuery } from '@tanstack/react-query'
import { Link, useParams } from 'react-router-dom'
import { getResource, listResourceRecommendations } from '../api/resources'
import { Badge } from '../components/ui/Badge'
import { Button } from '../components/ui/Button'
import { Card, CardHeader } from '../components/ui/Card'
import { ErrorState, EmptyState } from '../components/ui/ErrorState'
import { Skeleton, TableSkeleton } from '../components/ui/Skeleton'
import { getApiErrorMessage } from '../lib/api'
import {
  formatCurrency,
  formatDateTime,
  formatPercent,
  titleCase,
} from '../lib/format'

function statusTone(status: string): 'success' | 'warning' | 'neutral' | 'danger' {
  if (status === 'running' || status === 'active') return 'success'
  if (status === 'stopped' || status === 'idle') return 'warning'
  if (status === 'terminated' || status === 'deleted') return 'danger'
  return 'neutral'
}

function recStatusTone(status: string): 'neutral' | 'success' | 'warning' | 'accent' {
  if (status === 'applied' || status === 'accepted') return 'success'
  if (status === 'pending') return 'warning'
  return 'neutral'
}

export function ResourceDetailPage() {
  const { resourceId = '' } = useParams()

  const resourceQuery = useQuery({
    queryKey: ['resources', 'detail', resourceId],
    queryFn: () => getResource(resourceId),
    enabled: Boolean(resourceId),
  })

  const recommendationsQuery = useQuery({
    queryKey: ['resources', 'recommendations', resourceId],
    queryFn: () => listResourceRecommendations(resourceId),
    enabled: Boolean(resourceId),
  })

  if (resourceQuery.isError) {
    return (
      <div className="mx-auto max-w-lg py-16">
        <ErrorState
          title="Resource not found"
          message={getApiErrorMessage(resourceQuery.error, 'Could not load this resource.')}
          onRetry={() => void resourceQuery.refetch()}
        />
        <div className="mt-4 text-center">
          <Link to="/resources" className="text-sm font-semibold text-[var(--color-accent)] hover:underline">
            Back to resources
          </Link>
        </div>
      </div>
    )
  }

  const resource = resourceQuery.data
  const tags = resource ? Object.entries(resource.tags ?? {}) : []
  const metadata = resource ? Object.entries(resource.metadata ?? {}) : []
  const recs = recommendationsQuery.data?.items ?? []

  return (
    <div className="mx-auto flex max-w-[1400px] flex-col gap-6">
      <div className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <Link
            to="/resources"
            className="text-sm font-semibold text-[var(--color-accent)] hover:underline"
          >
            ← Resources
          </Link>
          {resourceQuery.isLoading || !resource ? (
            <div className="mt-3 space-y-2">
              <Skeleton className="h-8 w-64" />
              <Skeleton className="h-4 w-80" />
            </div>
          ) : (
            <>
              <h1 className="mt-2 font-[family-name:var(--font-display)] text-2xl font-semibold tracking-tight text-[var(--color-ink)] sm:text-3xl">
                {resource.resource_name}
              </h1>
              <p className="mt-1 font-mono text-sm text-[var(--color-ink-muted)]">
                {resource.resource_id}
              </p>
            </>
          )}
        </div>
        <Button
          variant="secondary"
          onClick={() => {
            void resourceQuery.refetch()
            void recommendationsQuery.refetch()
          }}
          disabled={resourceQuery.isFetching || recommendationsQuery.isFetching}
        >
          Refresh
        </Button>
      </div>

      {resourceQuery.isLoading || !resource ? (
        <div className="grid gap-4 lg:grid-cols-3">
          <Skeleton className="h-40" />
          <Skeleton className="h-40" />
          <Skeleton className="h-40" />
        </div>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <Card>
              <p className="text-xs font-semibold uppercase tracking-[0.08em] text-[var(--color-ink-muted)]">
                Monthly cost
              </p>
              <p className="mt-2 font-[family-name:var(--font-display)] text-2xl font-semibold tabular-nums text-[var(--color-ink)]">
                {formatCurrency(resource.monthly_cost_estimate, true)}
              </p>
            </Card>
            <Card>
              <p className="text-xs font-semibold uppercase tracking-[0.08em] text-[var(--color-ink-muted)]">
                Status
              </p>
              <div className="mt-3">
                <Badge tone={statusTone(resource.status)}>{titleCase(resource.status)}</Badge>
              </div>
            </Card>
            <Card>
              <p className="text-xs font-semibold uppercase tracking-[0.08em] text-[var(--color-ink-muted)]">
                Type / Provider
              </p>
              <p className="mt-2 text-lg font-semibold text-[var(--color-ink)]">
                {titleCase(resource.resource_type)} · {resource.provider.toUpperCase()}
              </p>
            </Card>
            <Card>
              <p className="text-xs font-semibold uppercase tracking-[0.08em] text-[var(--color-ink-muted)]">
                Region
              </p>
              <p className="mt-2 text-lg font-semibold text-[var(--color-ink)]">{resource.region}</p>
            </Card>
          </div>

          <div className="grid gap-4 lg:grid-cols-2">
            <Card>
              <CardHeader title="Details" description="Inventory metadata" />
              <dl className="space-y-3 text-sm">
                <div className="flex justify-between gap-4 border-b border-[var(--color-border)] pb-2">
                  <dt className="text-[var(--color-ink-muted)]">Organization</dt>
                  <dd className="font-mono text-xs text-[var(--color-ink)]">{resource.organization_id}</dd>
                </div>
                <div className="flex justify-between gap-4 border-b border-[var(--color-border)] pb-2">
                  <dt className="text-[var(--color-ink-muted)]">Created</dt>
                  <dd className="text-[var(--color-ink)]">{formatDateTime(resource.created_at)}</dd>
                </div>
                <div className="flex justify-between gap-4 border-b border-[var(--color-border)] pb-2">
                  <dt className="text-[var(--color-ink-muted)]">Updated</dt>
                  <dd className="text-[var(--color-ink)]">{formatDateTime(resource.updated_at)}</dd>
                </div>
                <div className="flex justify-between gap-4">
                  <dt className="text-[var(--color-ink-muted)]">Internal ID</dt>
                  <dd className="font-mono text-xs text-[var(--color-ink)]">{resource.id}</dd>
                </div>
              </dl>
            </Card>

            <Card>
              <CardHeader title="Tags & metadata" description="Provider tags and extras" />
              {tags.length === 0 && metadata.length === 0 ? (
                <EmptyState title="No tags or metadata" description="Nothing attached yet." />
              ) : (
                <div className="space-y-4">
                  {tags.length > 0 ? (
                    <div>
                      <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-[var(--color-ink-muted)]">
                        Tags
                      </p>
                      <div className="flex flex-wrap gap-2">
                        {tags.map(([key, value]) => (
                          <span
                            key={key}
                            className="rounded-md border border-[var(--color-border)] bg-[var(--color-surface)] px-2 py-1 text-xs text-[var(--color-ink)]"
                          >
                            <span className="text-[var(--color-ink-muted)]">{key}:</span> {value}
                          </span>
                        ))}
                      </div>
                    </div>
                  ) : null}
                  {metadata.length > 0 ? (
                    <div>
                      <p className="mb-2 text-xs font-semibold uppercase tracking-wide text-[var(--color-ink-muted)]">
                        Metadata
                      </p>
                      <dl className="space-y-2 text-sm">
                        {metadata.map(([key, value]) => (
                          <div
                            key={key}
                            className="flex justify-between gap-3 border-b border-[var(--color-border)] pb-2 last:border-0"
                          >
                            <dt className="text-[var(--color-ink-muted)]">{key}</dt>
                            <dd className="max-w-[60%] truncate text-right text-[var(--color-ink)]">
                              {typeof value === 'object' ? JSON.stringify(value) : String(value)}
                            </dd>
                          </div>
                        ))}
                      </dl>
                    </div>
                  ) : null}
                </div>
              )}
            </Card>
          </div>
        </>
      )}

      <Card padding={false}>
        <div className="p-5 pb-0">
          <CardHeader
            title="Recommendations"
            description="Optimization actions linked to this resource"
          />
        </div>
        {recommendationsQuery.isError ? (
          <div className="px-5 pb-5">
            <ErrorState
              title="Recommendations unavailable"
              message={getApiErrorMessage(recommendationsQuery.error)}
              onRetry={() => void recommendationsQuery.refetch()}
            />
          </div>
        ) : recommendationsQuery.isLoading ? (
          <div className="px-5 pb-5">
            <TableSkeleton rows={4} />
          </div>
        ) : recs.length === 0 ? (
          <div className="px-5 pb-5">
            <EmptyState
              title="No recommendations"
              description="Nothing linked to this resource yet."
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
                {recs.map((row) => (
                  <tr
                    key={row.id}
                    className="border-b border-[var(--color-border)] last:border-0 hover:bg-[color-mix(in_oklab,var(--color-accent)_4%,transparent)]"
                  >
                    <td className="max-w-[20rem] px-5 py-3">
                      <p className="font-semibold text-[var(--color-ink)]">{row.title}</p>
                      {row.description ? (
                        <p className="mt-0.5 line-clamp-2 text-xs text-[var(--color-ink-muted)]">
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
                      <Badge tone={recStatusTone(row.status)}>{titleCase(row.status)}</Badge>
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
