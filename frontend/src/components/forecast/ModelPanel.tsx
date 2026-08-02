import { Badge } from '../ui/Badge'
import { Card, CardHeader } from '../ui/Card'
import { EmptyState } from '../ui/ErrorState'
import type { ForecastModelInfo } from '../../types/api'

type ModelPanelProps = {
  models: ForecastModelInfo[]
  evaluation: Record<string, string>
  activeVersion: string | null
}

export function ModelPanel({ models, evaluation, activeVersion }: ModelPanelProps) {
  return (
    <div className="grid gap-4 lg:grid-cols-2">
      <Card padding={false}>
        <div className="p-5 pb-0">
          <CardHeader
            title="Forecast models"
            description="Versioned XGBoost artifacts"
          />
        </div>
        {models.length === 0 ? (
          <div className="px-5 pb-5">
            <EmptyState title="No models" description="Train a forecast model to see versions." />
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="min-w-full text-left text-sm">
              <thead className="border-y border-[var(--color-border)] bg-[color-mix(in_oklab,var(--color-ink)_3%,transparent)] text-xs uppercase tracking-wide text-[var(--color-ink-muted)]">
                <tr>
                  <th className="px-5 py-3 font-semibold">Version</th>
                  <th className="px-5 py-3 font-semibold">Status</th>
                  <th className="px-5 py-3 font-semibold">Metrics</th>
                </tr>
              </thead>
              <tbody>
                {models.map((m) => (
                  <tr
                    key={m.version}
                    className="border-b border-[var(--color-border)] last:border-0"
                  >
                    <td className="px-5 py-3 font-semibold text-[var(--color-ink)]">{m.version}</td>
                    <td className="px-5 py-3">
                      <Badge tone={m.active ? 'success' : 'neutral'}>
                        {m.active ? 'Active' : 'Inactive'}
                      </Badge>
                    </td>
                    <td className="max-w-xs px-5 py-3 text-xs text-[var(--color-ink-muted)]">
                      {m.metrics_summary ?? '—'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>

      <Card>
        <CardHeader
          title="Evaluation guide"
          description={
            activeVersion
              ? `Active model ${activeVersion}`
              : 'No active model selected'
          }
        />
        {Object.keys(evaluation).length === 0 ? (
          <EmptyState
            title="No evaluation notes"
            description="Activate a trained model to load metric explanations."
          />
        ) : (
          <dl className="space-y-3 text-sm">
            {Object.entries(evaluation).map(([key, value]) => (
              <div
                key={key}
                className="border-b border-[var(--color-border)] pb-3 last:border-0 last:pb-0"
              >
                <dt className="font-semibold uppercase tracking-wide text-[var(--color-ink-muted)] text-xs">
                  {key.replace(/_/g, ' ')}
                </dt>
                <dd className="mt-1 text-[var(--color-ink)]">{value}</dd>
              </div>
            ))}
          </dl>
        )}
      </Card>
    </div>
  )
}
