import { QueryClient, QueryClientProvider } from '@tanstack/react-query'
import { BrowserRouter, Navigate, Route, Routes } from 'react-router-dom'
import { useEffect } from 'react'
import { ProtectedRoute } from './components/auth/ProtectedRoute'
import { AppShell } from './components/layout/AppShell'
import { DashboardPage } from './pages/DashboardPage'
import { LoginPage } from './pages/LoginPage'
import { PlaceholderPage } from './pages/PlaceholderPage'
import { ResourceDetailPage } from './pages/ResourceDetailPage'
import { ResourcesPage } from './pages/ResourcesPage'
import { ForecastPage } from './pages/ForecastPage'
import { RecommendationsPage } from './pages/RecommendationsPage'
import { ReportsPage } from './pages/ReportsPage'
import { useAuthStore } from './stores/authStore'
import { useThemeStore } from './stores/themeStore'

const queryClient = new QueryClient({
  defaultOptions: {
    queries: {
      staleTime: 30_000,
      retry: 1,
      refetchOnWindowFocus: false,
    },
  },
})

function Bootstrap() {
  const applyTheme = useThemeStore((s) => s.applyTheme)
  const hydrateTokens = useAuthStore((s) => s.hydrateTokens)

  useEffect(() => {
    applyTheme()
    hydrateTokens()
  }, [applyTheme, hydrateTokens])

  return (
    <Routes>
      <Route path="/login" element={<LoginPage />} />
      <Route element={<ProtectedRoute />}>
        <Route element={<AppShell />}>
          <Route index element={<DashboardPage />} />
          <Route path="resources" element={<ResourcesPage />} />
          <Route path="resources/:resourceId" element={<ResourceDetailPage />} />
          <Route path="forecast" element={<ForecastPage />} />
          <Route path="recommendations" element={<RecommendationsPage />} />
          <Route
            path="anomalies"
            element={
              <PlaceholderPage title="Anomalies" description="Spend anomaly investigation" />
            }
          />
          <Route path="reports" element={<ReportsPage />} />
        </Route>
      </Route>
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

export default function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Bootstrap />
      </BrowserRouter>
    </QueryClientProvider>
  )
}
