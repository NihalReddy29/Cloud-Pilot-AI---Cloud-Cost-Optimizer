import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { describe, expect, it, vi } from 'vitest'
import { Pagination } from './Pagination'

const meta = {
  page: 2,
  page_size: 20,
  total: 55,
  total_pages: 3,
  has_next: true,
  has_prev: true,
}

describe('Pagination', () => {
  it('shows range and page numbers', () => {
    render(<Pagination meta={meta} onPageChange={() => undefined} />)
    expect(screen.getByText('21–40 of 55')).toBeInTheDocument()
    expect(screen.getByText('2 / 3')).toBeInTheDocument()
  })

  it('invokes onPageChange for next/previous', async () => {
    const user = userEvent.setup()
    const onPageChange = vi.fn()
    render(<Pagination meta={meta} onPageChange={onPageChange} />)
    await user.click(screen.getByRole('button', { name: 'Next' }))
    expect(onPageChange).toHaveBeenCalledWith(3)
    await user.click(screen.getByRole('button', { name: 'Previous' }))
    expect(onPageChange).toHaveBeenCalledWith(1)
  })

  it('disables previous on first page', () => {
    render(
      <Pagination
        meta={{ ...meta, page: 1, has_prev: false }}
        onPageChange={() => undefined}
      />,
    )
    expect(screen.getByRole('button', { name: 'Previous' })).toBeDisabled()
  })
})
