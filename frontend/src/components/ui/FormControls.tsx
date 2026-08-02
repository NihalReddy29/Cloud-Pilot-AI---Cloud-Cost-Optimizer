import type { InputHTMLAttributes, ReactNode, SelectHTMLAttributes } from 'react'

const fieldClass =
  'w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-2 text-sm text-[var(--color-ink)] outline-none ring-[var(--color-accent)] focus:ring-2'

type FieldProps = {
  label: string
  children: ReactNode
  className?: string
}

export function Field({ label, children, className = '' }: FieldProps) {
  return (
    <label className={`block min-w-0 ${className}`}>
      <span className="mb-1.5 block text-xs font-semibold uppercase tracking-wide text-[var(--color-ink-muted)]">
        {label}
      </span>
      {children}
    </label>
  )
}

export type SearchInputProps = InputHTMLAttributes<HTMLInputElement> & {
  label?: string
}

export function SearchInput({ label = 'Search', className = '', ...props }: SearchInputProps) {
  return (
    <Field label={label} className={className}>
      <input type="search" className={fieldClass} {...props} />
    </Field>
  )
}

export type SelectOption = { value: string; label: string }

export type SelectProps = SelectHTMLAttributes<HTMLSelectElement> & {
  label: string
  options: SelectOption[]
  allowEmpty?: boolean
  emptyLabel?: string
}

export function Select({
  label,
  options,
  allowEmpty = true,
  emptyLabel = 'All',
  className = '',
  ...props
}: SelectProps) {
  return (
    <Field label={label} className={className}>
      <select className={fieldClass} {...props}>
        {allowEmpty ? <option value="">{emptyLabel}</option> : null}
        {options.map((opt) => (
          <option key={opt.value} value={opt.value}>
            {opt.label}
          </option>
        ))}
      </select>
    </Field>
  )
}
