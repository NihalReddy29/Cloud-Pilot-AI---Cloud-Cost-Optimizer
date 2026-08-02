import { Link } from 'react-router-dom'
import { Badge } from '../ui/Badge'
import { Button } from '../ui/Button'
import { Card } from '../ui/Card'
import { formatCurrency, formatPercent, titleCase } from '../../lib/format'
import type { RecommendationRow } from '../../types/api'

function statusTone(status: string): 'neutral' | 'success' | 'warning' | 'accent' {
  if (status === 'applied' || status === 'accepted') return 'success'
  if (status === 'pending') return 'warning'
  if (status === 'dismissed' || status === 'rejected' || status === 'expired') return 'neutral'
  return 'accent'
}

type RecommendationCardProps = {
  recommendation: RecommendationRow
  onExplain: (row: RecommendationRow) => void
}

export function RecommendationCard({ recommendation, onExplain }: RecommendationCardProps) {
  const explanation = recommendation.explanation
  const action =
    explanation?.action ??
    (typeof recommendation.action_payload?.action === 'string'
      ? recommendation.action_payload.action
      : null)
  const probabilities = explanation?.probabilities ?? {}
  const topProbs = Object.entries(probabilities)
    .sort((a, b) => b[1] - a[1])
    .slice(0, 3)
  const topFeatures = explanation?.feature_importance_top ?? []
  const hasShap = Boolean(explanation?.shap?.explanation_id)

  return (
    <Card className="flex h-full flex-col">
      <div className="flex flex-wrap items-start justify-between gap-2">
        <Badge tone="accent">{titleCase(recommendation.category)}</Badge>
        <Badge tone={statusTone(recommendation.status)}>
          {titleCase(recommendation.status)}
        </Badge>
      </div>

      <h3 className="mt-3 font-[family-name:var(--font-display)] text-lg font-semibold tracking-tight text-[var(--color-ink)]">
        {recommendation.title}
      </h3>

      {recommendation.description ? (
        <p className="mt-2 line-clamp-3 text-sm leading-relaxed text-[var(--color-ink-muted)]">
          {recommendation.description}
        </p>
      ) : null}

      <div className="mt-4 grid grid-cols-2 gap-3 rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] p-3">
        <div>
          <p className="text-[10px] font-semibold uppercase tracking-[0.08em] text-[var(--color-ink-muted)]">
            Monthly savings
          </p>
          <p className="mt-1 font-[family-name:var(--font-display)] text-xl font-semibold tabular-nums text-[var(--color-success)]">
            {formatCurrency(recommendation.estimated_monthly_savings, true)}
          </p>
        </div>
        <div>
          <p className="text-[10px] font-semibold uppercase tracking-[0.08em] text-[var(--color-ink-muted)]">
            Confidence
          </p>
          <p className="mt-1 font-[family-name:var(--font-display)] text-xl font-semibold tabular-nums text-[var(--color-ink)]">
            {formatPercent(recommendation.confidence_score)}
          </p>
        </div>
        <div className="col-span-2 border-t border-[var(--color-border)] pt-3">
          <p className="text-[10px] font-semibold uppercase tracking-[0.08em] text-[var(--color-ink-muted)]">
            Current cost
          </p>
          <p className="mt-1 text-sm font-semibold tabular-nums text-[var(--color-ink)]">
            {formatCurrency(recommendation.current_monthly_cost, true)}
            {action ? (
              <span className="ml-2 font-normal text-[var(--color-ink-muted)]">
                · action {titleCase(String(action))}
              </span>
            ) : null}
          </p>
        </div>
      </div>

      <div className="mt-4 flex-1 space-y-3">
        <div>
          <p className="text-xs font-semibold uppercase tracking-[0.08em] text-[var(--color-ink-muted)]">
            Reasoning
          </p>
          {topProbs.length > 0 ? (
            <ul className="mt-2 space-y-1.5">
              {topProbs.map(([label, score]) => (
                <li key={label} className="flex items-center justify-between gap-2 text-sm">
                  <span className="text-[var(--color-ink)]">{titleCase(label)}</span>
                  <span className="tabular-nums text-[var(--color-ink-muted)]">
                    {formatPercent(score)}
                  </span>
                </li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-sm text-[var(--color-ink-muted)]">
              {recommendation.description ||
                'Model rationale will appear once probabilities are stored.'}
            </p>
          )}
        </div>

        {topFeatures.length > 0 ? (
          <div>
            <p className="text-xs font-semibold uppercase tracking-[0.08em] text-[var(--color-ink-muted)]">
              Top drivers
            </p>
            <div className="mt-2 flex flex-wrap gap-1.5">
              {topFeatures.slice(0, 4).map((f, i) => (
                <span
                  key={`${f.feature}-${i}`}
                  className="rounded-md border border-[var(--color-border)] bg-[var(--color-surface)] px-2 py-0.5 text-xs text-[var(--color-ink)]"
                >
                  {titleCase(String(f.feature ?? 'feature'))}
                </span>
              ))}
            </div>
          </div>
        ) : null}
      </div>

      <div className="mt-5 flex flex-wrap items-center gap-2 border-t border-[var(--color-border)] pt-4">
        <Button variant="primary" onClick={() => onExplain(recommendation)}>
          {hasShap ? 'View SHAP' : 'SHAP explain'}
        </Button>
        {recommendation.cloud_resource_id ? (
          <Link
            to={`/resources/${recommendation.cloud_resource_id}`}
            className="inline-flex items-center rounded-lg px-3 py-2 text-sm font-semibold text-[var(--color-accent)] hover:underline"
          >
            View resource
          </Link>
        ) : null}
      </div>
    </Card>
  )
}
