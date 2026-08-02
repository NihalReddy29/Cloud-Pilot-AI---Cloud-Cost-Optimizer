import {
  Area,
  AreaChart,
  Brush,
  CartesianGrid,
  Legend,
  Line,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { formatCurrency, formatDate } from '../../lib/format'
import type { ForecastHistoricalPoint } from '../../types/api'
import { ChartCard, chartTooltipStyle } from './ChartCard'

type HistoricalCostChartProps = {
  points: ForecastHistoricalPoint[]
  avg7d?: number | null
}

export function HistoricalCostChart({ points, avg7d }: HistoricalCostChartProps) {
  const data = points.map((p) => ({
    date: formatDate(p.date),
    rawDate: p.date,
    actual: p.actual_cost,
    avg7d: avg7d ?? undefined,
  }))

  return (
    <ChartCard
      title="Historical cost"
      description="Daily actual spend — drag the brush to zoom"
      empty={data.length === 0}
      emptyTitle="No historical metrics"
      emptyDescription="Collect daily_cost metrics to populate this chart."
    >
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="histFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="var(--color-chart-2)" stopOpacity={0.35} />
              <stop offset="100%" stopColor="var(--color-chart-2)" stopOpacity={0.02} />
            </linearGradient>
          </defs>
          <CartesianGrid stroke="var(--color-border)" strokeDasharray="3 3" vertical={false} />
          <XAxis
            dataKey="date"
            tick={{ fill: 'var(--color-ink-muted)', fontSize: 11 }}
            axisLine={false}
            tickLine={false}
            minTickGap={28}
          />
          <YAxis
            tickFormatter={(v: number) => formatCurrency(v)}
            width={72}
            tick={{ fill: 'var(--color-ink-muted)', fontSize: 11 }}
            axisLine={false}
            tickLine={false}
          />
          <Tooltip
            contentStyle={chartTooltipStyle}
            formatter={(value, name) => [
              formatCurrency(Number(value), true),
              name === 'avg7d' ? '7d avg' : 'Actual',
            ]}
          />
          <Legend />
          <Area
            type="monotone"
            dataKey="actual"
            name="Actual"
            stroke="var(--color-chart-2)"
            strokeWidth={2}
            fill="url(#histFill)"
            activeDot={{ r: 4 }}
          />
          {avg7d != null ? (
            <Line
              type="monotone"
              dataKey="avg7d"
              name="7d avg"
              stroke="var(--color-chart-3)"
              strokeDasharray="4 4"
              dot={false}
              strokeWidth={1.5}
            />
          ) : null}
          <Brush
            dataKey="date"
            height={28}
            stroke="var(--color-accent)"
            fill="color-mix(in oklab, var(--color-accent) 12%, transparent)"
            travellerWidth={8}
          />
        </AreaChart>
      </ResponsiveContainer>
    </ChartCard>
  )
}
