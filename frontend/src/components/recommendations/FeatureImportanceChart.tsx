import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Card, CardHeader } from '../ui/Card'
import { EmptyState } from '../ui/ErrorState'
import { titleCase } from '../../lib/format'
import type { ShapFeatureImportance } from '../../types/api'

type FeatureImportanceChartProps = {
  items: ShapFeatureImportance[]
  version?: string | null
  explanation?: string | Record<string, string>
}

export function FeatureImportanceChart({
  items,
  version,
  explanation,
}: FeatureImportanceChartProps) {
  const data = items.slice(0, 10).map((item) => ({
    feature: item.feature,
    importance: Number(item.mean_abs_shap ?? item.importance ?? 0),
  }))

  const note =
    typeof explanation === 'string'
      ? explanation
      : explanation && typeof explanation === 'object'
        ? Object.values(explanation)[0]
        : undefined

  return (
    <Card>
      <CardHeader
        title="Model feature importance"
        description={
          version
            ? `Random Forest drivers · active ${version}`
            : 'Random Forest drivers for recommendation actions'
        }
      />
      {data.length === 0 ? (
        <EmptyState
          title="No importance data"
          description="Train a recommendation model to populate Gini / SHAP importance."
        />
      ) : (
        <>
          <div className="h-72">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart
                data={data}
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
                  width={120}
                  tick={{ fill: 'var(--color-ink-muted)', fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                  tickFormatter={(v: string) => titleCase(v)}
                />
                <Tooltip
                  contentStyle={{
                    background: 'var(--color-surface-elevated)',
                    border: '1px solid var(--color-border)',
                    borderRadius: 8,
                  }}
                  formatter={(value) => [Number(value).toFixed(4), 'Importance']}
                  labelFormatter={(label) => titleCase(String(label))}
                />
                <Bar dataKey="importance" radius={[0, 5, 5, 0]}>
                  {data.map((row, i) => (
                    <Cell
                      key={row.feature}
                      fill={i < 3 ? 'var(--color-chart-1)' : 'var(--color-chart-2)'}
                    />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
          {note ? (
            <p className="mt-3 text-sm text-[var(--color-ink-muted)]">{String(note)}</p>
          ) : null}
        </>
      )}
    </Card>
  )
}
