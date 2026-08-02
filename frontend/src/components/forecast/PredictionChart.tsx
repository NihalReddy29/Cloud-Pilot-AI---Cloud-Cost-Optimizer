import {
  Area,
  AreaChart,
  Brush,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { formatCurrency, formatDate } from '../../lib/format'
import type { ForecastPredictionPoint } from '../../types/api'
import { ChartCard, chartTooltipStyle } from './ChartCard'

type PredictionChartProps = {
  points: ForecastPredictionPoint[]
}

export function PredictionChart({ points }: PredictionChartProps) {
  const data = points.map((p) => ({
    date: formatDate(p.date),
    predicted: p.predicted_cost,
    lower: p.lower_bound ?? undefined,
    upper: p.upper_bound ?? undefined,
  }))

  return (
    <ChartCard
      title="Prediction forecast"
      description="Model predictions with confidence bounds — brush to focus"
      empty={data.length === 0}
      emptyTitle="No predictions"
      emptyDescription="Run forecast predict to store upcoming cost points."
    >
      <ResponsiveContainer width="100%" height="100%">
        <AreaChart data={data} margin={{ top: 8, right: 12, left: 0, bottom: 0 }}>
          <defs>
            <linearGradient id="predFill" x1="0" y1="0" x2="0" y2="1">
              <stop offset="0%" stopColor="var(--color-chart-1)" stopOpacity={0.35} />
              <stop offset="100%" stopColor="var(--color-chart-1)" stopOpacity={0.02} />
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
            formatter={(value, name) => {
              const labels: Record<string, string> = {
                predicted: 'Predicted',
                lower: 'Lower bound',
                upper: 'Upper bound',
              }
              return [formatCurrency(Number(value), true), labels[String(name)] ?? String(name)]
            }}
          />
          <Legend />
          <Area
            type="monotone"
            dataKey="upper"
            name="Upper bound"
            stroke="transparent"
            fill="var(--color-chart-1)"
            fillOpacity={0.12}
            connectNulls
          />
          <Area
            type="monotone"
            dataKey="lower"
            name="Lower bound"
            stroke="transparent"
            fill="var(--color-surface-elevated)"
            fillOpacity={1}
            connectNulls
          />
          <Area
            type="monotone"
            dataKey="predicted"
            name="Predicted"
            stroke="var(--color-chart-1)"
            strokeWidth={2.25}
            fill="url(#predFill)"
            activeDot={{ r: 4 }}
          />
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
