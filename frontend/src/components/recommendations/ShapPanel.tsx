import { useEffect, useState } from 'react'
import { useMutation, useQuery } from '@tanstack/react-query'
import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ReferenceLine,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import {
  explainRecommendation,
  fetchShapVisualizationBlob,
  getExplanation,
} from '../../api/recommendations'
import { getApiErrorMessage } from '../../lib/api'
import { titleCase } from '../../lib/format'
import type { RecommendationRow, ShapLocalFeature } from '../../types/api'
import { Button } from '../ui/Button'
import { Card, CardHeader } from '../ui/Card'
import { ErrorState, EmptyState } from '../ui/ErrorState'
import { Skeleton } from '../ui/Skeleton'

type ShapPanelProps = {
  recommendation: RecommendationRow
  onClose: () => void
}

function localFeatures(rec: RecommendationRow): ShapLocalFeature[] {
  const local = rec.explanation?.shap?.local
  const tops = local?.top_features
  if (Array.isArray(tops) && tops.length > 0) {
    return tops.map((t) => ({
      feature: String(t.feature),
      shap_value: Number(t.shap_value ?? 0),
      feature_value: t.feature_value,
    }))
  }
  return []
}

export function ShapPanel({ recommendation, onClose }: ShapPanelProps) {
  const existingId = recommendation.explanation?.shap?.explanation_id
  const [imageUrl, setImageUrl] = useState<string | null>(null)

  const existingQuery = useQuery({
    queryKey: ['explain', existingId],
    queryFn: () => getExplanation(existingId!),
    enabled: Boolean(existingId),
  })

  const explainMutation = useMutation({
    mutationFn: () => explainRecommendation(recommendation.id),
  })

  const explanation = explainMutation.data ?? existingQuery.data
  const explanationId = explanation?.id ?? existingId
  const features =
    explanation?.instances?.[0]?.top_features?.map((t) => ({
      feature: String(t.feature),
      shap_value: Number(t.shap_value ?? 0),
      feature_value: t.feature_value,
    })) ?? localFeatures(recommendation)

  const chartData = features.slice(0, 10).map((f) => ({
    feature: f.feature,
    shap: f.shap_value,
  }))

  useEffect(() => {
    let revoked: string | null = null
    let cancelled = false

    async function loadImage() {
      if (!explanationId) {
        setImageUrl(null)
        return
      }
      try {
        const url = await fetchShapVisualizationBlob(explanationId, 'local')
        if (cancelled) {
          URL.revokeObjectURL(url)
          return
        }
        revoked = url
        setImageUrl(url)
      } catch {
        if (!cancelled) setImageUrl(null)
      }
    }

    void loadImage()
    return () => {
      cancelled = true
      if (revoked) URL.revokeObjectURL(revoked)
    }
  }, [explanationId])

  const loading = existingQuery.isLoading || explainMutation.isPending

  return (
    <div className="fixed inset-0 z-50 flex justify-end bg-slate-950/40 backdrop-blur-[2px]">
      <button type="button" className="flex-1 cursor-default" aria-label="Close panel" onClick={onClose} />
      <aside className="flex h-full w-full max-w-xl flex-col border-l border-[var(--color-border)] bg-[var(--color-surface-elevated)] shadow-2xl">
        <div className="flex items-start justify-between gap-3 border-b border-[var(--color-border)] px-5 py-4">
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.08em] text-[var(--color-ink-muted)]">
              SHAP explanation
            </p>
            <h2 className="mt-1 font-[family-name:var(--font-display)] text-lg font-semibold text-[var(--color-ink)]">
              {recommendation.title}
            </h2>
          </div>
          <Button variant="ghost" onClick={onClose}>
            Close
          </Button>
        </div>

        <div className="flex-1 space-y-5 overflow-y-auto p-5">
          <Card>
            <CardHeader
              title="Generate explanation"
              description="TreeExplainer contributions for the predicted action"
              action={
                <Button
                  variant="secondary"
                  disabled={explainMutation.isPending}
                  onClick={() => explainMutation.mutate()}
                >
                  {explainMutation.isPending ? 'Running…' : existingId ? 'Refresh SHAP' : 'Run SHAP'}
                </Button>
              }
            />
            {explainMutation.isError ? (
              <ErrorState
                title="SHAP failed"
                message={getApiErrorMessage(explainMutation.error)}
                onRetry={() => explainMutation.mutate()}
              />
            ) : null}
            {explanationId ? (
              <p className="text-xs text-[var(--color-ink-muted)]">
                Explanation ID · <span className="font-mono">{explanationId}</span>
                {explanation?.model_version ? ` · model ${String(explanation.model_version)}` : ''}
              </p>
            ) : (
              <p className="text-sm text-[var(--color-ink-muted)]">
                No SHAP artifact linked yet. Run SHAP to generate local and global plots.
              </p>
            )}
          </Card>

          <Card>
            <CardHeader
              title="Local feature contributions"
              description="Positive values push toward the predicted action"
            />
            {loading && chartData.length === 0 ? (
              <Skeleton className="h-64 w-full" />
            ) : chartData.length === 0 ? (
              <EmptyState
                title="No local contributions"
                description="Run SHAP to compute feature-level reasoning for this recommendation."
              />
            ) : (
              <div className="h-72">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart
                    data={chartData}
                    layout="vertical"
                    margin={{ top: 4, right: 12, left: 8, bottom: 4 }}
                  >
                    <CartesianGrid stroke="var(--color-border)" strokeDasharray="3 3" horizontal={false} />
                    <XAxis
                      type="number"
                      tick={{ fill: 'var(--color-ink-muted)', fontSize: 11 }}
                      axisLine={false}
                      tickLine={false}
                    />
                    <YAxis
                      type="category"
                      dataKey="feature"
                      width={110}
                      tick={{ fill: 'var(--color-ink-muted)', fontSize: 11 }}
                      axisLine={false}
                      tickLine={false}
                      tickFormatter={(v: string) => titleCase(v)}
                    />
                    <ReferenceLine x={0} stroke="var(--color-border)" />
                    <Tooltip
                      contentStyle={{
                        background: 'var(--color-surface-elevated)',
                        border: '1px solid var(--color-border)',
                        borderRadius: 8,
                      }}
                      formatter={(value) => [Number(value).toFixed(4), 'SHAP']}
                    />
                    <Bar dataKey="shap" radius={[0, 4, 4, 0]}>
                      {chartData.map((row) => (
                        <Cell
                          key={row.feature}
                          fill={
                            row.shap >= 0 ? 'var(--color-success)' : 'var(--color-danger)'
                          }
                        />
                      ))}
                    </Bar>
                  </BarChart>
                </ResponsiveContainer>
              </div>
            )}
          </Card>

          <Card>
            <CardHeader title="SHAP plot" description="Stored local explanation visualization" />
            {imageUrl ? (
              <img
                src={imageUrl}
                alt="SHAP local explanation"
                className="w-full rounded-lg border border-[var(--color-border)] bg-white"
              />
            ) : (
              <EmptyState
                title="Plot unavailable"
                description="Generate SHAP to render the local explanation PNG."
              />
            )}
          </Card>
        </div>
      </aside>
    </div>
  )
}
