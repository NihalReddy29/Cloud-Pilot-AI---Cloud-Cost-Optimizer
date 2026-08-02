import { useState, type FormEvent } from 'react'
import { Navigate, useNavigate } from 'react-router-dom'
import { Button } from '../components/ui/Button'
import { Card } from '../components/ui/Card'
import { getApiErrorMessage } from '../lib/api'
import { useAuthStore } from '../stores/authStore'
import { useThemeStore } from '../stores/themeStore'

type Mode = 'login' | 'register'

const inputClass =
  'w-full rounded-lg border border-[var(--color-border)] bg-[var(--color-surface)] px-3 py-2.5 text-sm text-[var(--color-ink)] outline-none ring-[var(--color-accent)] focus:ring-2'

function slugify(value: string): string {
  return value
    .trim()
    .toLowerCase()
    .replace(/[^a-z0-9]+/g, '-')
    .replace(/^-+|-+$/g, '')
    .slice(0, 100)
}

export function LoginPage() {
  const navigate = useNavigate()
  const accessToken = useAuthStore((s) => s.accessToken)
  const login = useAuthStore((s) => s.login)
  const register = useAuthStore((s) => s.register)
  const theme = useThemeStore((s) => s.theme)
  const toggleTheme = useThemeStore((s) => s.toggleTheme)

  const [mode, setMode] = useState<Mode>('login')
  const [email, setEmail] = useState('')
  const [password, setPassword] = useState('')
  const [fullName, setFullName] = useState('')
  const [organizationName, setOrganizationName] = useState('')
  const [organizationSlug, setOrganizationSlug] = useState('')
  const [slugTouched, setSlugTouched] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [submitting, setSubmitting] = useState(false)

  if (accessToken) {
    return <Navigate to="/" replace />
  }

  const switchMode = (next: Mode) => {
    setMode(next)
    setError(null)
  }

  const onOrgNameChange = (value: string) => {
    setOrganizationName(value)
    if (!slugTouched) {
      setOrganizationSlug(slugify(value))
    }
  }

  const onSubmit = async (event: FormEvent) => {
    event.preventDefault()
    setSubmitting(true)
    setError(null)
    try {
      if (mode === 'login') {
        await login(email.trim(), password)
      } else {
        const slug = organizationSlug.trim() || slugify(organizationName)
        if (slug.length < 2) {
          throw new Error('Organization slug must be at least 2 characters')
        }
        await register({
          email: email.trim(),
          password,
          fullName: fullName.trim(),
          organizationName: organizationName.trim(),
          organizationSlug: slug,
        })
      }
      navigate('/', { replace: true })
    } catch (err) {
      setError(
        getApiErrorMessage(
          err,
          mode === 'login' ? 'Invalid email or password' : 'Could not create account',
        ),
      )
    } finally {
      setSubmitting(false)
    }
  }

  return (
    <div className="relative flex min-h-screen items-center justify-center px-4 py-10">
      <button
        type="button"
        onClick={toggleTheme}
        className="absolute right-4 top-4 rounded-lg border border-[var(--color-border)] bg-[var(--color-surface-elevated)] px-3 py-2 text-sm font-semibold text-[var(--color-ink-muted)]"
      >
        {theme === 'dark' ? 'Light mode' : 'Dark mode'}
      </button>

      <Card className="w-full max-w-md">
        <p className="font-[family-name:var(--font-display)] text-2xl font-semibold tracking-tight text-[var(--color-ink)]">
          CloudPilot AI
        </p>
        <p className="mt-1 text-sm text-[var(--color-ink-muted)]">
          {mode === 'login'
            ? 'Sign in to your FinOps workspace'
            : 'Create an organization and owner account'}
        </p>

        <form className="mt-6 space-y-4" onSubmit={onSubmit}>
          {mode === 'register' ? (
            <>
              <label className="block" htmlFor="cp-full-name">
                <span className="mb-1.5 block text-sm font-semibold text-[var(--color-ink)]">
                  Full name
                </span>
                <input
                  id="cp-full-name"
                  type="text"
                  required
                  autoComplete="name"
                  value={fullName}
                  onChange={(e) => setFullName(e.target.value)}
                  className={inputClass}
                />
              </label>
              <label className="block" htmlFor="cp-org-name">
                <span className="mb-1.5 block text-sm font-semibold text-[var(--color-ink)]">
                  Organization name
                </span>
                <input
                  id="cp-org-name"
                  type="text"
                  required
                  value={organizationName}
                  onChange={(e) => onOrgNameChange(e.target.value)}
                  className={inputClass}
                />
              </label>
              <label className="block" htmlFor="cp-org-slug">
                <span className="mb-1.5 block text-sm font-semibold text-[var(--color-ink)]">
                  Organization slug
                </span>
                <input
                  id="cp-org-slug"
                  type="text"
                  required
                  minLength={2}
                  pattern="[a-z0-9]+(?:-[a-z0-9]+)*"
                  title="Lowercase letters, numbers, and hyphens only"
                  value={organizationSlug}
                  onChange={(e) => {
                    setSlugTouched(true)
                    setOrganizationSlug(e.target.value.toLowerCase())
                  }}
                  className={inputClass}
                />
                <span className="mt-1 block text-xs text-[var(--color-ink-muted)]">
                  Unique URL id, e.g. acme-cloud
                </span>
              </label>
            </>
          ) : null}

          <label className="block" htmlFor="cp-email">
            <span className="mb-1.5 block text-sm font-semibold text-[var(--color-ink)]">Email</span>
            <input
              id="cp-email"
              type="email"
              required
              autoComplete="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              className={inputClass}
            />
          </label>
          <label className="block" htmlFor="cp-password">
            <span className="mb-1.5 block text-sm font-semibold text-[var(--color-ink)]">
              Password
            </span>
            <input
              id="cp-password"
              type="password"
              required
              minLength={8}
              autoComplete={mode === 'login' ? 'current-password' : 'new-password'}
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              className={inputClass}
            />
            {mode === 'register' ? (
              <span className="mt-1 block text-xs text-[var(--color-ink-muted)]">
                At least 8 characters, include letters and numbers
              </span>
            ) : null}
          </label>

          {error ? (
            <p role="alert" className="text-sm font-medium text-[var(--color-danger)]">
              {error}
            </p>
          ) : null}

          <Button type="submit" className="w-full" disabled={submitting}>
            {submitting
              ? mode === 'login'
                ? 'Signing in…'
                : 'Creating account…'
              : mode === 'login'
                ? 'Sign in'
                : 'Create my account'}
          </Button>
        </form>

        {mode === 'login' ? (
          <div className="mt-6 border-t border-[var(--color-border)] pt-5 text-center">
            <p className="text-sm text-[var(--color-ink-muted)]">
              If you don&apos;t have an account
            </p>
            <Button
              type="button"
              variant="secondary"
              className="mt-3 w-full border-[var(--color-accent)] text-[var(--color-accent)] hover:bg-[var(--color-accent-soft)]"
              onClick={() => switchMode('register')}
            >
              Create account
            </Button>
          </div>
        ) : (
          <div className="mt-6 border-t border-[var(--color-border)] pt-5 text-center">
            <p className="text-sm text-[var(--color-ink-muted)]">Already have an account?</p>
            <Button
              type="button"
              variant="secondary"
              className="mt-3 w-full border-[var(--color-accent)] text-[var(--color-accent)] hover:bg-[var(--color-accent-soft)]"
              onClick={() => switchMode('login')}
            >
              Sign in
            </Button>
          </div>
        )}
      </Card>
    </div>
  )
}
