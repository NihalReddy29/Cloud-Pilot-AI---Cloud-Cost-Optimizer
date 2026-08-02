import { Component, type ErrorInfo, type ReactNode } from 'react'

type Props = { children: ReactNode }
type State = { error: Error | null }

export class ErrorBoundary extends Component<Props, State> {
  state: State = { error: null }

  static getDerivedStateFromError(error: Error): State {
    return { error }
  }

  componentDidCatch(error: Error, info: ErrorInfo): void {
    console.error('UI crash', error, info.componentStack)
  }

  render() {
    if (this.state.error) {
      return (
        <div className="mx-auto flex min-h-screen max-w-lg flex-col justify-center gap-4 px-4">
          <h1 className="font-[family-name:var(--font-display)] text-2xl font-semibold text-[var(--color-ink)]">
            Something went wrong
          </h1>
          <p className="text-sm text-[var(--color-ink-muted)]">{this.state.error.message}</p>
          <button
            type="button"
            className="rounded-lg bg-[var(--color-accent)] px-4 py-2 text-sm font-semibold text-white"
            onClick={() => {
              this.setState({ error: null })
              window.location.assign('/login')
            }}
          >
            Back to login
          </button>
        </div>
      )
    }
    return this.props.children
  }
}
