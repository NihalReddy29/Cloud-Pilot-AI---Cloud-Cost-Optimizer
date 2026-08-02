import { useEffect, useState } from 'react'
import { useQuery } from '@tanstack/react-query'
import { useSearchParams } from 'react-router-dom'
import { listResources, listResourcesForCharts } from '../api/resources'
import { ResourceCharts } from '../components/resources/ResourceCharts'
import { ResourcesDataTable } from '../components/resources/ResourcesDataTable'
import { Button } from '../components/ui/Button'
import { Card, CardHeader } from '../components/ui/Card'
import { ErrorState } from '../components/ui/ErrorState'
import { SearchInput, Select } from '../components/ui/FormControls'
import { ChartSkeleton, TableSkeleton } from '../components/ui/Skeleton'
import { getApiErrorMessage } from '../lib/api'
import { formatCurrency, formatNumber, titleCase } from '../lib/format'

const PROVIDERS = [
  { value: 'aws', label: 'AWS' },
  { value: 'azure', label: 'Azure' },
  { value: 'gcp', label: 'GCP' },
]

const RESOURCE_TYPES = [
  { value: 'ec2', label: 'EC2' },
  { value: 'rds', label: 'RDS' },
  { value: 's3', label: 'S3' },
  { value: 'lambda', label: 'Lambda' },
  { value: 'ebs', label: 'EBS' },
  { value: 'elb', label: 'ELB' },
  { value: 'other', label: 'Other' },
]

const STATUSES = [
  { value: 'running', label: 'Running' },
  { value: 'stopped', label: 'Stopped' },
  { value: 'terminated', label: 'Terminated' },
  { value: 'unknown', label: 'Unknown' },
]

function readParam(params: URLSearchParams, key: string, fallback = '') {
  return params.get(key) ?? fallback
}

export function ResourcesPage() {
  const [searchParams, setSearchParams] = useSearchParams()

  const page = Number(readParam(searchParams, 'page', '1')) || 1
  const pageSize = Number(readParam(searchParams, 'page_size', '20')) || 20
  const sortBy = readParam(searchParams, 'sort_by', 'monthly_cost_estimate')
  const sortOrder = (readParam(searchParams, 'sort_order', 'desc') as 'asc' | 'desc') || 'desc'
  const provider = readParam(searchParams, 'provider')
  const resourceType = readParam(searchParams, 'resource_type')
  const status = readParam(searchParams, 'status')
  const region = readParam(searchParams, 'region')
  const q = readParam(searchParams, 'q')

  const [searchDraft, setSearchDraft] = useState(q)
  const [regionDraft, setRegionDraft] = useState(region)

  const updateParams = (patch: Record<string, string>) => {
    const next = new URLSearchParams(searchParams)
    for (const [key, value] of Object.entries(patch)) {
      if (!value) next.delete(key)
      else next.set(key, value)
    }
    setSearchParams(next, { replace: true })
  }

  useEffect(() => {
    setSearchDraft(q)
    setRegionDraft(region)
  }, [q, region])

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
    queryKey: [
      'resources',
      'list',
      { page, pageSize, sortBy, sortOrder, provider, resourceType, status, region, q },
    ],
    queryFn: () =>
      listResources({
        page,
        page_size: pageSize,
        sort_by: sortBy,
        sort_order: sortOrder,
        provider,
        resource_type: resourceType,
        status,
        region,
        q,
      }),
  })

  const chartsQuery = useQuery({
    queryKey: ['resources', 'charts'],
    queryFn: listResourcesForCharts,
  })

  const onSort = (column: string) => {
    if (sortBy === column) {
      updateParams({ sort_order: sortOrder === 'asc' ? 'desc' : 'asc', page: '1' })
    } else {
      updateParams({ sort_by: column, sort_order: 'desc', page: '1' })
    }
  }

  const clearFilters = () => {
    setSearchParams({}, { replace: true })
    setSearchDraft('')
    setRegionDraft('')
  }

  const chartItems = chartsQuery.data?.items ?? []
  const totalCost = chartItems.reduce((sum, r) => sum + (r.monthly_cost_estimate ?? 0), 0)

  return (
    <div className="mx-auto flex max-w-[1400px] flex-col gap-6">
      <div className="flex flex-wrap items-end justify-between gap-4">
        <div>
          <h1 className="font-[family-name:var(--font-display)] text-2xl font-semibold tracking-tight text-[var(--color-ink)] sm:text-3xl">
            Resources
          </h1>
          <p className="mt-1 text-sm text-[var(--color-ink-muted)]">
            Cloud inventory with filters, sorting, and cost analytics
            {listQuery.data
              ? ` · ${formatNumber(listQuery.data.meta.total)} matching · ${formatCurrency(totalCost)} tracked`
              : ''}
          </p>
        </div>
        <Button
          variant="secondary"
          onClick={() => {
            void listQuery.refetch()
            void chartsQuery.refetch()
          }}
          disabled={listQuery.isFetching || chartsQuery.isFetching}
        >
          {listQuery.isFetching || chartsQuery.isFetching ? 'Refreshing…' : 'Refresh'}
        </Button>
      </div>

      {chartsQuery.isError ? (
        <ErrorState
          title="Charts unavailable"
          message={getApiErrorMessage(chartsQuery.error)}
          onRetry={() => void chartsQuery.refetch()}
        />
      ) : chartsQuery.isLoading ? (
        <div className="grid gap-4 xl:grid-cols-3">
          <ChartSkeleton />
          <ChartSkeleton />
          <ChartSkeleton />
        </div>
      ) : (
        <ResourceCharts resources={chartItems} />
      )}

      <Card padding={false}>
        <div className="space-y-4 p-5">
          <CardHeader
            title="Inventory"
            description="Search, filter, and sort your cloud resources"
            action={
              <Button variant="ghost" onClick={clearFilters}>
                Clear filters
              </Button>
            }
          />

          <div className="grid gap-3 md:grid-cols-2 xl:grid-cols-6">
            <SearchInput
              className="md:col-span-2 xl:col-span-2"
              placeholder="Name or resource ID"
              value={searchDraft}
              onChange={(e) => setSearchDraft(e.target.value)}
            />
            <Select
              label="Provider"
              options={PROVIDERS}
              value={provider}
              onChange={(e) => updateParams({ provider: e.target.value, page: '1' })}
            />
            <Select
              label="Type"
              options={RESOURCE_TYPES}
              value={resourceType}
              onChange={(e) => updateParams({ resource_type: e.target.value, page: '1' })}
            />
            <Select
              label="Status"
              options={STATUSES}
              value={status}
              onChange={(e) => updateParams({ status: e.target.value, page: '1' })}
            />
            <SearchInput
              label="Region"
              placeholder="e.g. us-east-1"
              value={regionDraft}
              onChange={(e) => setRegionDraft(e.target.value)}
              onBlur={() => {
                if (regionDraft !== region) updateParams({ region: regionDraft, page: '1' })
              }}
              onKeyDown={(e) => {
                if (e.key === 'Enter' && regionDraft !== region) {
                  updateParams({ region: regionDraft, page: '1' })
                }
              }}
            />
          </div>

          {(provider || resourceType || status || region || q) && (
            <p className="text-xs text-[var(--color-ink-muted)]">
              Active filters:
              {[provider && `provider=${provider}`,
                resourceType && `type=${titleCase(resourceType)}`,
                status && `status=${titleCase(status)}`,
                region && `region=${region}`,
                q && `search="${q}"`,
              ]
                .filter(Boolean)
                .join(' · ')}
            </p>
          )}
        </div>

        {listQuery.isError ? (
          <div className="px-5 pb-5">
            <ErrorState
              title="Failed to load resources"
              message={getApiErrorMessage(listQuery.error)}
              onRetry={() => void listQuery.refetch()}
            />
          </div>
        ) : listQuery.isLoading || !listQuery.data ? (
          <div className="px-5 pb-5">
            <TableSkeleton rows={8} />
          </div>
        ) : (
          <ResourcesDataTable
            rows={listQuery.data.items}
            meta={listQuery.data.meta}
            sortBy={sortBy}
            sortOrder={sortOrder}
            onSort={onSort}
            onPageChange={(nextPage) => updateParams({ page: String(nextPage) })}
            pageSize={pageSize}
            onPageSizeChange={(size) =>
              updateParams({ page_size: String(size), page: '1' })
            }
          />
        )}
      </Card>
    </div>
  )
}
