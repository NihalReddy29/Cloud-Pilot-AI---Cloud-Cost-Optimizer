import { api } from '../lib/api'
import type { CloudResource, Page, RecommendationRow } from '../types/api'

export type ResourceListParams = {
  page?: number
  page_size?: number
  sort_by?: string
  sort_order?: 'asc' | 'desc'
  provider?: string
  resource_type?: string
  status?: string
  region?: string
  q?: string
}

export type S3Bucket = {
  name: string
  region: string
  creation_date: string | null
  object_count: number
  total_size_bytes: number
  total_size_human: string
  tags: Record<string, string>
  status: string
}

export type S3BucketsResponse = {
  success: boolean
  error?: string
  total_buckets: number
  region_scanned?: string
  buckets: S3Bucket[]
}

export async function listResources(params: ResourceListParams = {}): Promise<Page<CloudResource>> {
  const { data } = await api.get<Page<CloudResource>>('/resources', {
    params: {
      page: params.page ?? 1,
      page_size: params.page_size ?? 20,
      sort_by: params.sort_by ?? 'monthly_cost_estimate',
      sort_order: params.sort_order ?? 'desc',
      provider: params.provider || undefined,
      resource_type: params.resource_type || undefined,
      status: params.status || undefined,
      region: params.region || undefined,
      q: params.q || undefined,
    },
  })
  return data
}

export async function getResource(resourceId: string): Promise<CloudResource> {
  const { data } = await api.get<CloudResource>(`/resources/${resourceId}`)
  return data
}

export async function listResourceRecommendations(
  cloudResourceId: string,
  pageSize = 20,
): Promise<Page<RecommendationRow>> {
  const { data } = await api.get<Page<RecommendationRow>>('/recommendations', {
    params: {
      page: 1,
      page_size: pageSize,
      cloud_resource_id: cloudResourceId,
      sort_by: 'estimated_monthly_savings',
      sort_order: 'desc',
    },
  })
  return data
}

/** Larger page for chart aggregations (still org-scoped server-side). */
export async function listResourcesForCharts(): Promise<Page<CloudResource>> {
  return listResources({
    page: 1,
    page_size: 200,
    sort_by: 'monthly_cost_estimate',
    sort_order: 'desc',
  })
}

/** Live AWS scan — returns all S3 buckets including empty ones. */
export async function fetchS3Buckets(): Promise<S3BucketsResponse> {
  const { data } = await api.get<S3BucketsResponse>('/aws/s3-buckets')
  return data
}

