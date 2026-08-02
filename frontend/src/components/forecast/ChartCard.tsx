import type { ReactNode } from 'react'
import { Card, CardHeader } from '../ui/Card'
import { EmptyState } from '../ui/ErrorState'

export const chartTooltipStyle = {
  background: 'var(--color-surface-elevated)',
  border: '1px solid var(--color-border)',
  borderRadius: 8,
  color: 'var(--color-ink)',
}

type ChartCardProps = {
  title: string
  description?: string
  action?: ReactNode
  empty?: boolean
  emptyTitle?: string
  emptyDescription?: string
  children: ReactNode
  heightClass?: string
}

export function ChartCard({
  title,
  description,
  action,
  empty,
  emptyTitle = 'No data',
  emptyDescription,
  children,
  heightClass = 'h-80',
}: ChartCardProps) {
  return (
    <Card>
      <CardHeader title={title} description={description} action={action} />
      {empty ? (
        <EmptyState title={emptyTitle} description={emptyDescription} />
      ) : (
        <div className={`w-full ${heightClass}`}>{children}</div>
      )}
    </Card>
  )
}
