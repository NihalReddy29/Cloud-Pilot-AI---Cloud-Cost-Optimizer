import { render, screen } from '@testing-library/react'
import { describe, expect, it } from 'vitest'
import { Badge } from './Badge'

describe('Badge', () => {
  it('renders label text', () => {
    render(<Badge>Pending</Badge>)
    expect(screen.getByText('Pending')).toBeInTheDocument()
  })

  it('applies tone class', () => {
    const { container } = render(<Badge tone="success">Ready</Badge>)
    expect(container.firstChild).toHaveClass('bg-emerald-50')
  })
})
