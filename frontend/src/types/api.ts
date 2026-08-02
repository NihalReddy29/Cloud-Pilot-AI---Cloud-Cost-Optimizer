export type PageMeta = {
  page: number
  page_size: number
  total: number
  total_pages: number
  has_next: boolean
  has_prev: boolean
}

export type Page<T> = {
  items: T[]
  meta: PageMeta
}

export type ApiErrorBody = {
  error: string
  code: string
  details?: unknown
  request_id?: string | null
}

export type DashboardKpis = {
  resource_count: number
  estimated_monthly_cost: number
  open_anomalies: number
  pending_recommendations: number
  potential_monthly_savings: number
  latest_forecast_cost: number | null
  latest_forecast_date: string | null
}

export type DashboardSummary = {
  organization_id: string
  generated_at: string
  cache_hit?: boolean
  kpis: DashboardKpis
}

export type CloudResource = {
  id: string
  organization_id: string
  provider: string
  resource_type: string
  resource_id: string
  resource_name: string
  region: string
  status: string
  monthly_cost_estimate: number | null
  tags: Record<string, string>
  metadata: Record<string, unknown>
  created_at: string | null
  updated_at: string | null
}

export type ForecastRow = {
  id: string
  organization_id?: string
  cloud_resource_id?: string | null
  forecast_date: string
  horizon_days: number
  predicted_cost: number
  lower_bound: number | null
  upper_bound: number | null
  currency: string
  features_snapshot?: Record<string, unknown>
  created_at: string | null
}

export type ForecastHistoricalPoint = {
  date: string
  actual_cost: number
}

export type ForecastPredictionPoint = {
  id: string
  date: string
  predicted_cost: number
  lower_bound: number | null
  upper_bound: number | null
  horizon_days: number
  currency: string
}

export type ForecastTrend = {
  latest_actual: number | null
  avg_7d: number | null
  avg_30d: number | null
  change_7d_pct: number | null
  direction: 'up' | 'down' | 'flat' | string
  slope_per_day: number | null
  volatility_30d: number | null
  next_predicted: number | null
  forecast_vs_7d_avg_pct: number | null
  historical_points: number
  prediction_points: number
}

export type ForecastBreakdownItem = {
  key: string
  cost: number
}

export type ForecastAnalytics = {
  organization_id: string
  generated_at: string
  window_days: number
  historical: ForecastHistoricalPoint[]
  predictions: ForecastPredictionPoint[]
  trend: ForecastTrend
  breakdown: {
    by_type: ForecastBreakdownItem[]
    by_region: ForecastBreakdownItem[]
    by_provider: ForecastBreakdownItem[]
  }
}

export type ForecastModelInfo = {
  version: string
  active: boolean
  metadata: Record<string, unknown>
  metrics: Record<string, unknown>
  metrics_summary: string | null
}

export type RecommendationExplanation = {
  source?: string
  model_version?: string
  action?: string
  probabilities?: Record<string, number>
  feature_importance_top?: Array<{ feature?: string; importance?: number; [key: string]: unknown }>
  recorded_at?: string
  resource_id?: string
  shap?: {
    explanation_id?: string
    model_version?: string
    global_feature_importance?: ShapFeatureImportance[]
    local?: ShapLocalInstance | null
    visualizations?: Record<string, string>
    stored_at?: string
  }
  [key: string]: unknown
}

export type RecommendationRow = {
  id: string
  organization_id?: string
  cloud_resource_id?: string | null
  title: string
  description: string | null
  category: string
  status: string
  current_monthly_cost: number | null
  estimated_monthly_savings: number | null
  confidence_score: number | null
  explanation?: RecommendationExplanation | null
  action_payload?: Record<string, unknown> | null
  created_at: string | null
}

export type ShapFeatureImportance = {
  feature: string
  mean_abs_shap?: number
  importance?: number
  [key: string]: unknown
}

export type ShapLocalFeature = {
  feature: string
  shap_value: number
  feature_value?: number | string | null
}

export type ShapLocalInstance = {
  index?: number
  base_value?: number
  prediction?: number | string
  top_features?: ShapLocalFeature[]
  [key: string]: unknown
}

export type ShapExplanation = {
  id?: string
  model_type?: string
  model_version?: string
  algorithm?: string
  feature_importance?: ShapFeatureImportance[]
  global_feature_importance?: ShapFeatureImportance[]
  instances?: ShapLocalInstance[]
  visualizations?: Record<string, string>
  predictions?: Array<{
    index: number
    action: string
    confidence: number
    probabilities: Record<string, number>
  }>
  [key: string]: unknown
}

export type FeatureImportanceGuide = {
  active_version: string | null
  feature_importance: ShapFeatureImportance[]
  explanation: string | Record<string, string>
}

export type ReportRow = {
  id: string
  organization_id: string
  generated_by: string | null
  report_type: string
  status: string
  title: string
  period_start: string | null
  period_end: string | null
  storage_uri: string | null
  error_message: string | null
  summary: Record<string, unknown>
  formats: string[]
  created_at: string | null
  updated_at: string | null
}

export type ReportSchedule = {
  id: string
  organization_id: string
  name: string
  report_type: string
  formats: string[]
  cadence: string
  day_of_month: number
  enabled: boolean
  created_at: string
  last_run_at: string | null
}

export type AnomalyRow = {
  id: string
  severity: string
  status: string
  title: string
  message: string | null
  metric_value: number | null
  threshold_value: number | null
  created_at: string | null
}

export type UserProfile = {
  id: string
  email: string
  full_name: string
  role: string
  organization_id: string
  is_active: boolean
}

export type AuthResponse = {
  user: UserProfile
  tokens: {
    access_token: string
    refresh_token: string
    token_type: string
    expires_in: number
    role: string
  }
}
