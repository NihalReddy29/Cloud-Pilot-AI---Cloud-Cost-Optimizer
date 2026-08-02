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
import { formatCurrency, titleCase } from '../../lib/format'
import type { CloudResource } from '../../types/api'

const COLORS = [
  'var(--color-chart-1)',
  'var(--color-chart-2)',
  'var(--color-chart-3)',
  'var(--color-chart-4)',
  'var(--color-chart-5)',
]

type CostByTypeChartProps = {
  resources: CloudResource[]
}

export function CostByTypeChart({ resources }: CostByTypeChartProps) {
  const byType = new Map<string, number>()
  for (const r of resources) {
    const key = r.resource_type || 'unknown'
    byType.set(key, (byType.get(key) ?? 0) + (r.monthly_cost_estimate ?? 0))
  }

  const data = [...byType.entries()]
    .map(([type, cost]) => ({ type: titleCase(type), cost }))
    .sort((a, b) => b.cost - a.cost)
    .slice(0, 8)

  return (
    <Card>
      <CardHeader
        title="Cost by resource type"
        description="Top categories from current inventory"
      />
      {data.length === 0 ? (
        <EmptyState
          title="No resource costs"
          description="Connect inventory to see spend by type."
        />
      ) : (
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <BarChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 24 }}>
              <CartesianGrid stroke="var(--color-border)" strokeDasharray="3 3" vertical={false} />
              <XAxis
                dataKey="type"
                tick={{ fill: 'var(--color-ink-muted)', fontSize: 11 }}
                axisLine={false}
                tickLine={false}
                interval={0}
                angle={-20}
                textAnchor="end"
                height={48}
              />
              <YAxis
                tickFormatter={(v: number) => formatCurrency(v)}
                width={72}
                tick={{ fill: 'var(--color-ink-muted)', fontSize: 12 }}
                axisLine={false}
                tickLine={false}
              />
              <Tooltip
                contentStyle={{
                  background: 'var(--color-surface-elevated)',
                  border: '1px solid var(--color-border)',
                  borderRadius: 8,
                  color: 'var(--color-ink)',
                }}
                formatter={(value) => formatCurrency(Number(value), true)}
              />
              <Bar dataKey="cost" radius={[6, 6, 0, 0]}>
                {data.map((_, i) => (
                  <Cell key={data[i].type} fill={COLORS[i % COLORS.length]} />
                ))}
              </Bar>
            </BarChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  )
}
