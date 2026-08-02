import { api } from '../lib/api'
import type {
  AnomalyRow,
  CloudResource,
  DashboardSummary,
  ForecastRow,
  Page,
  RecommendationRow,
} from '../types/api'

export async function fetchDashboardSummary(): Promise<DashboardSummary> {
  const { data } = await api.get<DashboardSummary>('/dashboard/summary')
  return data
}

export async function fetchResources(pageSize = 50): Promise<Page<CloudResource>> {
  const { data } = await api.get<Page<CloudResource>>('/resources', {
    params: {
      page: 1,
      page_size: pageSize,
      sort_by: 'monthly_cost_estimate',
      sort_order: 'desc',
    },
  })
  return data
}

export async function fetchForecasts(pageSize = 30): Promise<Page<ForecastRow>> {
  const { data } = await api.get<Page<ForecastRow>>('/forecast', {
    params: {
      page: 1,
      page_size: pageSize,
      sort_by: 'forecast_date',
      sort_order: 'asc',
    },
  })
  return data
}

export async function fetchRecommendations(pageSize = 8): Promise<Page<RecommendationRow>> {
  const { data } = await api.get<Page<RecommendationRow>>('/recommendations', {
    params: {
      page: 1,
      page_size: pageSize,
      sort_by: 'estimated_monthly_savings',
      sort_order: 'desc',
    },
  })
  return data
}

export async function fetchAnomalies(pageSize = 8): Promise<Page<AnomalyRow>> {
  const { data } = await api.get<Page<AnomalyRow>>('/anomalies', {
    params: {
      page: 1,
      page_size: pageSize,
      sort_by: 'created_at',
      sort_order: 'desc',
    },
  })
  return data
}
