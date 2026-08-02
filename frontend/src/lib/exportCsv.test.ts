import { describe, expect, it, vi } from 'vitest'
import { exportToCsv } from './exportCsv'

describe('exportToCsv', () => {
  it('creates a downloadable blob without throwing', () => {
    const click = vi.fn()
    const anchor = {
      click,
      href: '',
      download: '',
    } as unknown as HTMLAnchorElement

    const createElement = document.createElement.bind(document)
    vi.spyOn(document, 'createElement').mockImplementation((tag: string) => {
      if (tag === 'a') return anchor
      return createElement(tag)
    })

    Object.defineProperty(URL, 'createObjectURL', {
      configurable: true,
      writable: true,
      value: vi.fn(() => 'blob:mock'),
    })
    Object.defineProperty(URL, 'revokeObjectURL', {
      configurable: true,
      writable: true,
      value: vi.fn(),
    })

    exportToCsv('recs.csv', [
      { id: '1', title: 'Downsize', savings: 100 },
      { id: '2', title: 'Reserve', savings: 50 },
    ])
    expect(click).toHaveBeenCalled()
  })
})
