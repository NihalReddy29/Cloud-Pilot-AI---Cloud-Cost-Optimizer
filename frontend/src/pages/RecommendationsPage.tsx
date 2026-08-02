import { useEffect, useMemo, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useSearchParams } from 'react-router-dom'
import {
  fetchRecommendationFeatureImportance,
  listRecommendations,
} from '../api/recommendations'
import { FeatureImportanceChart } from '../components/recommendations/FeatureImportanceChart'
import { RecommendationCard } from '../components/recommendations/RecommendationCard'
import { SavingsSummaryCards } from '../components/recommendations/SavingsSummaryCards'
import { ShapPanel } from '../components/recommendations/ShapPanel'
import { Button } from '../components/ui/Button'
import { Card, CardHeader } from '../components/ui/Card'
import { ErrorState, EmptyState } from '../components/ui/ErrorState'
import { SearchInput, Select } from '../components/ui/FormControls'
import { Pagination } from '../components/ui/Pagination'
import { ChartSkeleton, KpiSkeleton, Skeleton } from '../components/ui/Skeleton'
import { getApiErrorMessage } from '../lib/api'
import { exportToCsv } from '../lib/exportCsv'
import { formatCurrency, formatPercent, titleCase } from '../lib/format'
import type { RecommendationRow } from '../types/api'

const CATEGORIES = [
  { value: 'rightsizing', label: 'Rightsizing' },
  { value: 'idle_resource', label: 'Idle resource' },
  { value: 'reserved_instance', label: 'Reserved instance' },
  { value: 'storage', label: 'Storage' },
  { value: 'networking', label: 'Networking' },
  { value: 'other', label: 'Other' },
]

const STATUSES = [
  { value: 'pending', label: 'Pending' },
  { value: 'accepted', label: 'Accepted' },
  { value: 'dismissed', label: 'Dismissed' },
  { value: 'applied', label: 'Applied' },
  { value: 'expired', label: 'Expired' },
]

const SORT_OPTIONS = [
  { value: 'estimated_monthly_savings', label: 'Savings' },
  { value: 'confidence_score', label: 'Confidence' },
  { value: 'created_at', label: 'Created' },
  { value: 'title', label: 'Title' },
  { value: 'category', label: 'Category' },
  { value: 'status', label: 'Status' },
]

function param(params: URLSearchParams, key: string, fallback = '') {
  return params.get(key) ?? fallback
}

export function RecommendationsPage() {
  const [searchParams, setSearchParams] = useSearchParams()
  const page = Number(param(searchParams, 'page', '1')) || 1
  const pageSize = Number(param(searchParams, 'page_size', '12')) || 12
  const sortBy = param(searchParams, 'sort_by', 'estimated_monthly_savings')
  const sortOrder = (param(searchParams, 'sort_order', 'desc') as 'asc' | 'desc') || 'desc'
  const category = param(searchParams, 'category')
  const status = param(searchParams, 'status')
  const q = param(searchParams, 'q')
  const minSavings = param(searchParams, 'min_savings')

  const [searchDraft, setSearchDraft] = useState(q)
  const [minSavingsDraft, setMinSavingsDraft] = useState(minSavings)
  const [selected, setSelected] = useState<RecommendationRow | null>(null)

  useEffect(() => {
    setSearchDraft(q)
    setMinSavingsDraft(minSavings)
  }, [q, minSavings])

  const updateParams = (patch: Record<string, string>) => {
    const next = new URLSearchParams(searchParams)
    for (const [key, value] of Object.entries(patch)) {
      if (!value) next.delete(key)
      else next.set(key, value)
    }
    setSearchParams(next, { replace: true })
  }

  useEffect(() => {
    const handle = window.setTimeout(() => {
      if (searchDraft === q) return
      const next = new URLSearchParams(searchParams)
      if (!searchDraft) next.delete('q')
      else next.set('q', searchDraft)
      next.set('page', '1')
      setSearchParams(next, { replace: true })
    }, 350)
    return () => window.clearTimeout(handle)
  }, [searchDraft, q, searchParams, setSearchParams])

  const listQuery = useQuery({
    queryKey: ['recommendations', 'list', { page, pageSize, sortBy, sortOrder, category, status }],
    queryFn: () =>
      listRecommendations({
        page,
        page_size: pageSize,
        sort_by: sortBy,
        sort_order: sortOrder,
        category,
        status,
      }),
  })

  const importanceQuery = useQuery({
    queryKey: ['recommendations', 'feature-importance'],
    queryFn: () => fetchRecommendationFeatureImportance(),
  })

  const filteredRows = useMemo(() => {
    const items = listQuery.data?.items ?? []
    const needle = q.trim().toLowerCase()
    const min = minSavings ? Number(minSavings) : null
    return items.filter((row) => {
      if (min != null && !Number.isNaN(min) && (row.estimated_monthly_savings ?? 0) < min) {
        return false
      }
      if (!needle) return true
      const hay = `${row.title} ${row.description ?? ''} ${row.category} ${row.status}`.toLowerCase()
      return hay.includes(needle)
    })
  }, [listQuery.data?.items, q, minSavings])

  const clearFilters = () => {
    setSearchParams({}, { replace: true })
    setSearchDraft('')
    setMinSavingsDraft('')
  }

  const onExport = () => {
    const rows = filteredRows.map((r) => ({
      id: r.id,
      title: r.title,
      category: r.category,
      status: r.status,
      estimated_monthly_savings: r.estimated_monthly_savings ?? '',
      current_monthly_cost: r.current_monthly_cost ?? '',
      confidence_score: r.confidence_score ?? '',
      action: r.explanation?.action ?? '',
      cloud_resource_id: r.cloud_resource_id ?? '',
      created_at: r.created_at ?? '',
      description: r.description ?? '',
    }))
    const stamp = new Date().toISOString().slice(0, 10)
    exportToCsv(`cloudpilot-recommendations-${stamp}.csv`, rows)
  }

  if (listQuery.isError && !listQuery.data) {
    return (
      <div className="mx-auto max-w-lg py-16">
        <ErrorState
          title="Recommendations unavailable"
          message={getApiErrorMessage(listQuery.error)}
          onRetry={() => void listQuery.refetch()}
        />
      </div>
    )
  }

  const loading = listQuery.isLoading && !listQuery.data

  return (
    <div className="mx-auto flex max-w-[1400px] flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-[family-name:var(--font-display)] text-2xl font-semibold tracking-tight text-[var(--color-ink)] sm:text-3xl">
            Recommendations
          </h1>
          <p className="mt-1 text-sm text-[var(--color-ink-muted)]">
            Optimization actions with savings, reasoning, and SHAP explanations
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant="secondary" onClick={onExport} disabled={filteredRows.length === 0}>
            Export CSV
          </Button>
          <Button
            variant="secondary"
            onClick={() => {
              void listQuery.refetch()
              void importanceQuery.refetch()
            }}
            disabled={listQuery.isFetching}
          >
            {listQuery.isFetching ? 'Refreshing…' : 'Refresh'}
          </Button>
        </div>
      </div>

      {loading ? (
        <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-5">
          {Array.from({ length: 5 }).map((_, i) => (
            <KpiSkeleton key={i} />
          ))}
        </div>
      ) : (
        <SavingsSummaryCards
          rows={filteredRows}
          totalMatching={listQuery.data?.meta.total ?? 0}
        />
      )}

      {importanceQuery.isError ? (
        <ErrorState
          title="Feature importance unavailable"
          message={getApiErrorMessage(importanceQuery.error)}
          onRetry={() => void importanceQuery.refetch()}
        />
      ) : importanceQuery.isLoading ? (
        <ChartSkeleton />
      ) : (
        <FeatureImportanceChart
          items={importanceQuery.data?.feature_importance ?? []}
          version={importanceQuery.data?.active_version}
          explanation={importanceQuery.data?.explanation}
        />
      )}

      <Card padding={false}>
        <div className="space-y-4 p-5">
          <CardHeader
            title="Recommendation cards"
            description="Filter, review savings, and open SHAP explanations"
            action={
              <Button variant="ghost" onClick={clearFilters}>
                Clear filters
              </Button>
            }
          />

          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-6">
            <SearchInput
              className="md:col-span-2"
              placeholder="Search title or description"
              value={searchDraft}
              onChange={(e) => setSearchDraft(e.target.value)}
            />
            <Select
              label="Category"
              options={CATEGORIES}
              value={category}
              onChange={(e) => updateParams({ category: e.target.value, page: '1' })}
            />
            <Select
              label="Status"
              options={STATUSES}
              value={status}
              onChange={(e) => updateParams({ status: e.target.value, page: '1' })}
            />
            <Select
              label="Sort by"
              options={SORT_OPTIONS}
              allowEmpty={false}
              value={sortBy}
              onChange={(e) => updateParams({ sort_by: e.target.value, page: '1' })}
            />
            <Select
              label="Order"
              options={[
                { value: 'desc', label: 'Descending' },
                { value: 'asc', label: 'Ascending' },
              ]}
              allowEmpty={false}
              value={sortOrder}
              onChange={(e) => updateParams({ sort_order: e.target.value, page: '1' })}
            />
          </div>

          <div className="grid gap-3 sm:grid-cols-2 lg:max-w-md">
            <SearchInput
              label="Min savings ($)"
              type="number"
              min={0}
              placeholder="e.g. 50"
              value={minSavingsDraft}
              onChange={(e) => setMinSavingsDraft(e.target.value)}
              onBlur={() => {
                if (minSavingsDraft !== minSavings) {
                  updateParams({ min_savings: minSavingsDraft, page: '1' })
                }
              }}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && minSavingsDraft !== minSavings) {
                  updateParams({ min_savings: minSavingsDraft, page: '1' })
                }
              }}
            />
            <div className="flex items-end text-xs text-[var(--color-ink-muted)]">
              {(category || status || q || minSavings) && (
                <p>
                  Active:
                  {[
                    category && titleCase(category),
                    status && titleCase(status),
                    q && `"${q}"`,
                    minSavings && `≥ ${formatCurrency(Number(minSavings))}`,
                  ]
                    .filter(Boolean)
                    .join(' · ')}
                </p>
              )}
            </div>
          </div>
        </div>

        {loading ? (
          <div className="grid gap-4 px-5 pb-5 sm:grid-cols-2 xl:grid-cols-3">
            {Array.from({ length: 6 }).map((_, i) => (
              <Skeleton key={i} className="h-80 w-full" />
            ))}
          </div>
        ) : filteredRows.length === 0 ? (
          <div className="px-5 pb-5">
            <EmptyState
              title="No recommendations"
              description="Adjust filters or run the recommendation model to generate actions."
            />
          </div>
        ) : (
          <>
            <div className="grid gap-4 px-5 pb-2 sm:grid-cols-2 xl:grid-cols-3">
              {filteredRows.map((row) => (
                <RecommendationCard
                  key={row.id}
                  recommendation={row}
                  onExplain={setSelected}
                />
              ))}
            </div>
            {listQuery.data ? (
              <Pagination
                meta={listQuery.data.meta}
                pageSize={pageSize}
                onPageChange={(next) => updateParams({ page: String(next) })}
                onPageSizeChange={(size) =>
                  updateParams({ page_size: String(size), page: '1' })
                }
                pageSizeOptions={[6, 12, 24]}
              />
            ) : null}
            <p className="px-5 pb-4 text-xs text-[var(--color-ink-muted)]">
              Showing {filteredRows.length} card
              {filteredRows.length === 1 ? '' : 's'}
              {q || minSavings ? ' after client filters' : ''}
              {filteredRows[0]?.confidence_score != null
                ? ` · top confidence ${formatPercent(filteredRows[0].confidence_score)}`
                : ''}
            </p>
          </>
        )}
      </Card>

      {selected ? (
        <ShapPanel recommendation={selected} onClose={() => setSelected(null)} />
      ) : null}
    </div>
  )
}
