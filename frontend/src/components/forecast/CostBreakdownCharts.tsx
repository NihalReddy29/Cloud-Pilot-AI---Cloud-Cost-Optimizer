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
import { formatCurrency, titleCase } from '../../lib/format'
import type { ForecastBreakdownItem } from '../../types/api'
import { ChartCard, chartTooltipStyle } from './ChartCard'

const COLORS = [
  'var(--color-chart-1)',
  'var(--color-chart-2)',
  'var(--color-chart-3)',
  'var(--color-chart-4)',
  'var(--color-chart-5)',
]

type CostBreakdownChartsProps = {
  byType: ForecastBreakdownItem[]
  byRegion: ForecastBreakdownItem[]
  byProvider: ForecastBreakdownItem[]
}

export function CostBreakdownCharts({
  byType,
  byRegion,
  byProvider,
}: CostBreakdownChartsProps) {
  const typeData = byType.slice(0, 8).map((i) => ({ name: titleCase(i.key), cost: i.cost }))
  const regionData = byRegion.slice(0, 8).map((i) => ({ name: i.key, cost: i.cost }))
  const providerData = byProvider.map((i) => ({
    name: i.key.toUpperCase(),
    cost: i.cost,
  }))

  return (
    <div className="grid gap-4 xl:grid-cols-3">
      <ChartCard
        title="Cost by type"
        description="Inventory monthly estimate"
        empty={typeData.length === 0}
        emptyTitle="No type breakdown"
        heightClass="h-72"
      >
        <ResponsiveContainer width="100%" height="100%">
          <BarChart data={typeData} margin={{ top: 4, right: 4, left: 0, bottom: 24 }}>
            <CartesianGrid stroke="var(--color-border)" strokeDasharray="3 3" vertical={false} />
            <XAxis
              dataKey="name"
              tick={{ fill: 'var(--color-ink-muted)', fontSize: 11 }}
              axisLine={false}
              tickLine={false}
              interval={0}
              angle={-18}
              textAnchor="end"
              height={44}
            />
            <YAxis
              tickFormatter={(v: number) => formatCurrency(v)}
              width={64}
              tick={{ fill: 'var(--color-ink-muted)', fontSize: 11 }}
              axisLine={false}
              tickLine={false}
            />
            <Tooltip
              contentStyle={chartTooltipStyle}
              formatter={(value) => formatCurrency(Number(value), true)}
            />
            <Bar dataKey="cost" radius={[5, 5, 0, 0]}>
              {typeData.map((row, i) => (
                <Cell key={row.name} fill={COLORS[i % COLORS.length]} />
              ))}
            </Bar>
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>

      <ChartCard
        title="Cost by region"
        description="Geographic concentration"
        empty={regionData.length === 0}
        emptyTitle="No region breakdown"
        heightClass="h-72"
      >
        <ResponsiveContainer width="100%" height="100%">
          <BarChart
            data={regionData}
            layout="vertical"
            margin={{ top: 4, right: 8, left: 8, bottom: 0 }}
          >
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
              contentStyle={chartTooltipStyle}
              formatter={(value) => formatCurrency(Number(value), true)}
            />
            <Bar dataKey="cost" fill="var(--color-chart-2)" radius={[0, 5, 5, 0]} />
          </BarChart>
        </ResponsiveContainer>
      </ChartCard>

      <ChartCard
        title="Cost by provider"
        description="Cloud mix"
        empty={providerData.length === 0}
        emptyTitle="No provider breakdown"
        heightClass="h-72"
      >
        <ResponsiveContainer width="100%" height="100%">
          <PieChart>
            <Pie
              data={providerData}
              dataKey="cost"
              nameKey="name"
              innerRadius={48}
              outerRadius={78}
              paddingAngle={2}
            >
              {providerData.map((row, i) => (
                <Cell key={row.name} fill={COLORS[i % COLORS.length]} />
              ))}
            </Pie>
            <Tooltip
              contentStyle={chartTooltipStyle}
              formatter={(value) => formatCurrency(Number(value), true)}
            />
          </PieChart>
        </ResponsiveContainer>
      </ChartCard>
    </div>
  )
}
