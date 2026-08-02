import {
  Bar,
  BarChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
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

function aggregate(
  resources: CloudResource[],
  key: keyof Pick<CloudResource, 'resource_type' | 'region' | 'status' | 'provider'>,
) {
  const map = new Map<string, number>()
  for (const r of resources) {
    const k = String(r[key] || 'unknown')
    map.set(k, (map.get(k) ?? 0) + (r.monthly_cost_estimate ?? 0))
  }
  return [...map.entries()]
    .map(([name, cost]) => ({ name: titleCase(name), cost }))
    .sort((a, b) => b.cost - a.cost)
}

type ResourceChartsProps = {
  resources: CloudResource[]
}

export function ResourceCharts({ resources }: ResourceChartsProps) {
  const byType = aggregate(resources, 'resource_type').slice(0, 8)
  const byRegion = aggregate(resources, 'region').slice(0, 6)
  const byStatus = aggregate(resources, 'status')

  return (
    <div className="grid gap-4 xl:grid-cols-3">
      <Card>
        <CardHeader title="Cost by type" description="Estimated monthly spend" />
        {byType.length === 0 ? (
          <EmptyState title="No data" description="Inventory is empty." />
        ) : (
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={byType} margin={{ top: 4, right: 4, left: 0, bottom: 20 }}>
                <CartesianGrid stroke="var(--color-border)" strokeDasharray="3 3" vertical={false} />
                <XAxis
                  dataKey="name"
                  tick={{ fill: 'var(--color-ink-muted)', fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                  interval={0}
                  angle={-18}
                  textAnchor="end"
                  height={42}
                />
                <YAxis
                  tickFormatter={(v: number) => formatCurrency(v)}
                  width={64}
                  tick={{ fill: 'var(--color-ink-muted)', fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  contentStyle={{
                    background: 'var(--color-surface-elevated)',
                    border: '1px solid var(--color-border)',
                    borderRadius: 8,
                  }}
                  formatter={(value) => formatCurrency(Number(value), true)}
                />
                <Bar dataKey="cost" radius={[5, 5, 0, 0]}>
                  {byType.map((row, i) => (
                    <Cell key={row.name} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Bar>
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </Card>

      <Card>
        <CardHeader title="Cost by region" description="Geographic concentration" />
        {byRegion.length === 0 ? (
          <EmptyState title="No data" description="Inventory is empty." />
        ) : (
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <BarChart data={byRegion} layout="vertical" margin={{ top: 4, right: 8, left: 8, bottom: 0 }}>
                <CartesianGrid stroke="var(--color-border)" strokeDasharray="3 3" horizontal={false} />
                <XAxis
                  type="number"
                  tickFormatter={(v: number) => formatCurrency(v)}
                  tick={{ fill: 'var(--color-ink-muted)', fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                />
                <YAxis
                  type="category"
                  dataKey="name"
                  width={88}
                  tick={{ fill: 'var(--color-ink-muted)', fontSize: 11 }}
                  axisLine={false}
                  tickLine={false}
                />
                <Tooltip
                  contentStyle={{
                    background: 'var(--color-surface-elevated)',
                    border: '1px solid var(--color-border)',
                    borderRadius: 8,
                  }}
                  formatter={(value) => formatCurrency(Number(value), true)}
                />
                <Bar dataKey="cost" fill="var(--color-chart-2)" radius={[0, 5, 5, 0]} />
              </BarChart>
            </ResponsiveContainer>
          </div>
        )}
      </Card>

      <Card>
        <CardHeader title="Cost by status" description="Lifecycle mix" />
        {byStatus.length === 0 ? (
          <EmptyState title="No data" description="Inventory is empty." />
        ) : (
          <div className="h-56">
            <ResponsiveContainer width="100%" height="100%">
              <PieChart>
                <Pie
                  data={byStatus}
                  dataKey="cost"
                  nameKey="name"
                  innerRadius={48}
                  outerRadius={78}
                  paddingAngle={2}
                >
                  {byStatus.map((row, i) => (
                    <Cell key={row.name} fill={COLORS[i % COLORS.length]} />
                  ))}
                </Pie>
                <Tooltip
                  contentStyle={{
                    background: 'var(--color-surface-elevated)',
                    border: '1px solid var(--color-border)',
                    borderRadius: 8,
                  }}
                  formatter={(value) => formatCurrency(Number(value), true)}
                />
              </PieChart>
            </ResponsiveContainer>
            <ul className="mt-1 flex flex-wrap justify-center gap-x-3 gap-y-1 text-xs text-[var(--color-ink-muted)]">
              {byStatus.map((row, i) => (
                <li key={row.name} className="inline-flex items-center gap-1.5">
                  <span
                    className="inline-block size-2 rounded-full"
                    style={{ background: COLORS[i % COLORS.length] }}
                  />
                  {row.name}
                </li>
              ))}
            </ul>
          </div>
        )}
      </Card>
    </div>
  )
}
