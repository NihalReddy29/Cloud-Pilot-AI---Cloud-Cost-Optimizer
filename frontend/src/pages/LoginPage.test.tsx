import { render, screen } from '@testing-library/react'
import userEvent from '@testing-library/user-event'
import { MemoryRouter } from 'react-router-dom'
import { beforeEach, describe, expect, it, vi } from 'vitest'
import { LoginPage } from '../pages/LoginPage'
import { useAuthStore } from '../stores/authStore'

vi.mock('../stores/themeStore', () => ({
  useThemeStore: (selector: (s: { theme: string; toggleTheme: () => void }) => unknown) =>
    selector({ theme: 'light', toggleTheme: vi.fn() }),
}))

describe('LoginPage', () => {
  beforeEach(() => {
    useAuthStore.setState({
      user: null,
      accessToken: null,
      refreshToken: null,
    })
  })

  it('renders sign-in form with create account at bottom', () => {
    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>,
    )
    expect(screen.getByText('CloudPilot AI')).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Sign in' })).toBeInTheDocument()
    expect(screen.getByText(/If you don't have an account/i)).toBeInTheDocument()
    expect(screen.getByRole('button', { name: 'Create account' })).toBeInTheDocument()
  })

  it('submits credentials through auth store login', async () => {
    const user = userEvent.setup()
    const login = vi.fn().mockResolvedValue(undefined)
    useAuthStore.setState({ login, register: vi.fn() })

    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>,
    )

    await user.type(screen.getByLabelText('Email'), 'owner@example.com')
    await user.type(screen.getByLabelText('Password'), 'SecurePass1')
    await user.click(screen.getByRole('button', { name: 'Sign in' }))

    expect(login).toHaveBeenCalledWith('owner@example.com', 'SecurePass1')
  })

  it('can switch to create account and register', async () => {
    const user = userEvent.setup()
    const register = vi.fn().mockResolvedValue(undefined)
    useAuthStore.setState({ login: vi.fn(), register })

    render(
      <MemoryRouter>
        <LoginPage />
      </MemoryRouter>,
    )

    await user.click(screen.getByRole('button', { name: 'Create account' }))
    await user.type(screen.getByLabelText('Full name'), 'Ada Lovelace')
    await user.type(screen.getByLabelText('Organization name'), 'Analytical Engines')
    await user.type(screen.getByLabelText('Email'), 'ada@example.com')
    await user.type(screen.getByLabelText(/^Password/), 'SecurePass1')
    await user.click(screen.getByRole('button', { name: 'Create my account' }))

    expect(register).toHaveBeenCalledWith({
      email: 'ada@example.com',
      password: 'SecurePass1',
      fullName: 'Ada Lovelace',
      organizationName: 'Analytical Engines',
      organizationSlug: 'analytical-engines',
    })
  })
})
