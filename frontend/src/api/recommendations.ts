import { api } from '../lib/api'
import type {
  FeatureImportanceGuide,
  Page,
  RecommendationRow,
  ShapExplanation,
} from '../types/api'

export type RecommendationListParams = {
  page?: number
  page_size?: number
  sort_by?: string
  sort_order?: 'asc' | 'desc'
  category?: string
  status?: string
}

export async function listRecommendations(
  params: RecommendationListParams = {},
): Promise<Page<RecommendationRow>> {
  const { data } = await api.get<Page<RecommendationRow>>('/recommendations', {
    params: {
      page: params.page ?? 1,
      page_size: params.page_size ?? 24,
      sort_by: params.sort_by ?? 'estimated_monthly_savings',
      sort_order: params.sort_order ?? 'desc',
      category: params.category || undefined,
      status: params.status || undefined,
    },
  })
  return data
}

export async function fetchRecommendationFeatureImportance(
  version?: string,
): Promise<FeatureImportanceGuide> {
  const { data } = await api.get<FeatureImportanceGuide>('/recommendations/feature-importance', {
    params: version ? { version } : undefined,
  })
  return data
}

export async function explainRecommendation(
  recommendationId: string,
): Promise<ShapExplanation> {
  const { data } = await api.post<ShapExplanation>('/explain/recommendations', {
    recommendation_id: recommendationId,
    store: true,
    use_sample_data: true,
  })
  return data
}

export async function getExplanation(explanationId: string): Promise<ShapExplanation> {
  const { data } = await api.get<ShapExplanation>(`/explain/${explanationId}`)
  return data
}

/** Authenticated PNG fetch for SHAP plots. */
export async function fetchShapVisualizationBlob(
  explanationId: string,
  kind: 'global' | 'local' = 'local',
): Promise<string> {
  const { data } = await api.get<Blob>(`/explain/${explanationId}/visualizations/${kind}`, {
    responseType: 'blob',
  })
  return URL.createObjectURL(data)
}
