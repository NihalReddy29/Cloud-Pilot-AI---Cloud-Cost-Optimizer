import {
  Brush,
  CartesianGrid,
  Legend,
  Line,
  LineChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { formatCurrency, formatDate } from '../../lib/format'
import type {
  ForecastHistoricalPoint,
  ForecastPredictionPoint,
} from '../../types/api'
import { ChartCard, chartTooltipStyle } from './ChartCard'

type CombinedTrendChartProps = {
  historical: ForecastHistoricalPoint[]
  predictions: ForecastPredictionPoint[]
}

export function CombinedTrendChart({ historical, predictions }: CombinedTrendChartProps) {
  const map = new Map<
    string,
    { date: string; actual?: number; predicted?: number; lower?: number; upper?: number }
  >()

  for (const p of historical) {
    map.set(p.date, { date: p.date, actual: p.actual_cost })
  }
  for (const p of predictions) {
    const existing = map.get(p.date) ?? { date: p.date }
    existing.predicted = p.predicted_cost
    existing.lower = p.lower_bound ?? undefined
    existing.upper = p.upper_bound ?? undefined
    map.set(p.date, existing)
  }

  const data = [...map.values()]
    .sort((a, b) => a.date.localeCompare(b.date))
    .map((row) => ({
      ...row,
      label: formatDate(row.date),
    }))

  return (
    <ChartCard
      title="Trend analysis"
      description="Actual vs predicted on a shared timeline — interactive brush + legend"
      empty={data.length === 0}
      emptyTitle="No trend series"
      emptyDescription="Need historical metrics and/or stored forecasts."
      heightClass="h-96"
    >
      <ResponsiveContainer width="100%" height="100%">
        <LineChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
          <CartesianGrid stroke="var(--color-border)" strokeDasharray="3 3" vertical={false} />
          <XAxis
            dataKey="label"
            tick={{ fill: 'var(--color-ink-muted)', fontSize: 11 }}
            axisLine={false}
            tickLine={false}
            minTickGap={32}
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
              String(name),
            ]}
          />
          <Legend />
          <Line
            type="monotone"
            dataKey="actual"
            name="Actual"
            stroke="var(--color-chart-2)"
            strokeWidth={2}
            dot={false}
            connectNulls={false}
            activeDot={{ r: 4 }}
          />
          <Line
            type="monotone"
            dataKey="predicted"
            name="Predicted"
            stroke="var(--color-chart-1)"
            strokeWidth={2.25}
            strokeDasharray="6 4"
            dot={false}
            connectNulls
            activeDot={{ r: 4 }}
          />
          <Line
            type="monotone"
            dataKey="upper"
            name="Upper"
            stroke="var(--color-chart-1)"
            strokeOpacity={0.35}
            strokeWidth={1}
            dot={false}
            connectNulls
          />
          <Line
            type="monotone"
            dataKey="lower"
            name="Lower"
            stroke="var(--color-chart-1)"
            strokeOpacity={0.35}
            strokeWidth={1}
            dot={false}
            connectNulls
          />
          <Brush
            dataKey="label"
            height={28}
            stroke="var(--color-accent)"
            fill="color-mix(in oklab, var(--color-accent) 12%, transparent)"
            travellerWidth={8}
          />
        </LineChart>
      </ResponsiveContainer>
    </ChartCard>
  )
}
