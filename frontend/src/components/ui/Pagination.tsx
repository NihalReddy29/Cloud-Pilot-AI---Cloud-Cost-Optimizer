import { Button } from './Button'
import type { PageMeta } from '../../types/api'

type PaginationProps = {
  meta: PageMeta
  onPageChange: (page: number) => void
  pageSize?: number
  onPageSizeChange?: (size: number) => void
  pageSizeOptions?: number[]
}

export function Pagination({
  meta,
  onPageChange,
  pageSize,
  onPageSizeChange,
  pageSizeOptions = [10, 20, 50],
}: PaginationProps) {
  const from = meta.total === 0 ? 0 : (meta.page - 1) * meta.page_size + 1
  const to = Math.min(meta.page * meta.page_size, meta.total)

  return (
    <div className="flex flex-wrap items-center justify-between gap-3 border-t border-[var(--color-border)] px-5 py-3">
      <p className="text-sm text-[var(--color-ink-muted)]">
        {meta.total === 0 ? 'No results' : `${from}–${to} of ${meta.total}`}
      </p>

      <div className="flex flex-wrap items-center gap-2">
        {onPageSizeChange ? (
          <label className="flex items-center gap-2 text-sm text-[var(--color-ink-muted)]">
            Rows
            <select
              className="rounded-md border border-[var(--color-border)] bg-[var(--color-surface)] px-2 py-1 text-sm text-[var(--color-ink)]"
              value={pageSize ?? meta.page_size}
              onChange={(e) => onPageSizeChange(Number(e.target.value))}
            >
              {pageSizeOptions.map((n) => (
                <option key={n} value={n}>
                  {n}
                </option>
              ))}
            </select>
          </label>
        ) : null}

        <Button
          variant="secondary"
          disabled={!meta.has_prev}
          onClick={() => onPageChange(meta.page - 1)}
        >
          Previous
        </Button>
        <span className="min-w-16 text-center text-sm tabular-nums text-[var(--color-ink-muted)]">
          {meta.total_pages === 0 ? '0 / 0' : `${meta.page} / ${meta.total_pages}`}
        </span>
        <Button
          variant="secondary"
          disabled={!meta.has_next}
          onClick={() => onPageChange(meta.page + 1)}
        >
          Next
        </Button>
      </div>
    </div>
  )
}
