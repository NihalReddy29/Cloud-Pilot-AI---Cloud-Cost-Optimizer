import { describe, expect, it } from 'vitest'
import {
  formatCurrency,
  formatDate,
  formatNumber,
  formatPercent,
  titleCase,
} from '../lib/format'

describe('format helpers', () => {
  it('formats currency and handles empty values', () => {
    expect(formatCurrency(null)).toBe('—')
    expect(formatCurrency(1200)).toMatch(/\$1,200/)
    expect(formatCurrency(12.5, true)).toMatch(/\$12\.50/)
  })

  it('formats numbers and percents', () => {
    expect(formatNumber(1500)).toBe('1,500')
    expect(formatNumber(undefined)).toBe('—')
    expect(formatPercent(0.856)).toBe('86%')
    expect(formatPercent(null)).toBe('—')
  })

  it('formats dates and title-cases labels', () => {
    expect(formatDate('2026-08-01')).toMatch(/Aug/)
    expect(formatDate(null)).toBe('—')
    expect(titleCase('idle_resource')).toBe('Idle Resource')
  })
})
