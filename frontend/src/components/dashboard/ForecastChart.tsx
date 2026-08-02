import {
  Area,
  AreaChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts'
import { Card, CardHeader } from '../ui/Card'
import { EmptyState } from '../ui/ErrorState'
import { formatCurrency, formatDate } from '../../lib/format'
import type { ForecastRow } from '../../types/api'

type ForecastChartProps = {
  forecasts: ForecastRow[]
}

export function ForecastChart({ forecasts }: ForecastChartProps) {
  const data = forecasts.map((f) => ({
    date: formatDate(f.forecast_date),
    predicted: f.predicted_cost,
    lower: f.lower_bound ?? undefined,
    upper: f.upper_bound ?? undefined,
  }))

  return (
    <Card>
      <CardHeader
        title="Cost forecast"
        description="Predicted spend with confidence bounds where available"
      />
      {data.length === 0 ? (
        <EmptyState
          title="No forecast points"
          description="Train or run a forecast to populate this chart."
        />
      ) : (
        <div className="h-72 w-full">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart data={data} margin={{ top: 8, right: 8, left: 0, bottom: 0 }}>
              <defs>
                <linearGradient id="forecastFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="var(--color-chart-1)" stopOpacity={0.35} />
                  <stop offset="100%" stopColor="var(--color-chart-1)" stopOpacity={0.02} />
                </linearGradient>
              </defs>
              <CartesianGrid stroke="var(--color-border)" strokeDasharray="3 3" vertical={false} />
              <XAxis
                dataKey="date"
                tick={{ fill: 'var(--color-ink-muted)', fontSize: 12 }}
                axisLine={false}
                tickLine={false}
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
              <Area
                type="monotone"
                dataKey="upper"
                stroke="transparent"
                fill="var(--color-chart-2)"
                fillOpacity={0.12}
                connectNulls
              />
              <Area
                type="monotone"
                dataKey="lower"
                stroke="transparent"
                fill="var(--color-surface-elevated)"
                fillOpacity={1}
                connectNulls
              />
              <Area
                type="monotone"
                dataKey="predicted"
                stroke="var(--color-chart-1)"
                strokeWidth={2.25}
                fill="url(#forecastFill)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      )}
    </Card>
  )
}
