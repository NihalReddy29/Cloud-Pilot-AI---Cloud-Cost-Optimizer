import { api } from '../lib/api'
import type {
  ForecastAnalytics,
  ForecastModelInfo,
  ForecastRow,
  Page,
} from '../types/api'

export async function fetchForecastAnalytics(days = 90): Promise<ForecastAnalytics> {
  const { data } = await api.get<ForecastAnalytics>('/forecast/analytics', {
    params: { days },
  })
  return data
}

export async function listForecasts(params?: {
  page?: number
  page_size?: number
  sort_by?: string
  sort_order?: 'asc' | 'desc'
}): Promise<Page<ForecastRow>> {
  const { data } = await api.get<Page<ForecastRow>>('/forecast', {
    params: {
      page: params?.page ?? 1,
      page_size: params?.page_size ?? 50,
      sort_by: params?.sort_by ?? 'forecast_date',
      sort_order: params?.sort_order ?? 'asc',
    },
  })
  return data
}

export async function listForecastModels(): Promise<ForecastModelInfo[]> {
  const { data } = await api.get<ForecastModelInfo[]>('/forecast/models')
  return data
}

export async function fetchForecastEvaluation(): Promise<{
  active_version: string | null
  evaluation: Record<string, string>
}> {
  const { data } = await api.get<{
    active_version: string | null
    evaluation: Record<string, string>
  }>('/forecast/evaluation')
  return data
}
