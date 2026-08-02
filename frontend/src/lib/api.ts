import axios, { type AxiosError, type InternalAxiosRequestConfig } from 'axios'
import type { ApiErrorBody } from '../types/api'

const API_BASE = import.meta.env.VITE_API_BASE_URL ?? '/api/v1'
const MAX_RETRIES = 2
const RETRY_BASE_MS = 300

type RetryConfig = InternalAxiosRequestConfig & { _retryCount?: number }

export const api = axios.create({
  baseURL: API_BASE,
  headers: { 'Content-Type': 'application/json' },
  timeout: 30_000,
})

api.interceptors.request.use((config) => {
  const token = localStorage.getItem('cp_access_token')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

api.interceptors.response.use(
  (response) => response,
  async (error: AxiosError) => {
    const config = error.config as RetryConfig | undefined
    if (!config) throw error

    const status = error.response?.status

    if (status === 401 && !config.url?.includes('/auth/login') && !config.url?.includes('/auth/register')) {
      localStorage.removeItem('cp_access_token')
      localStorage.removeItem('cp-auth')
      if (window.location.pathname !== '/login') {
        window.location.href = '/login'
      }
    }

    const retriableStatus = status === 429 || status === 502 || status === 503 || status === 504
    const networkError = !error.response
    const method = (config.method ?? 'get').toLowerCase()
    const idempotent = method === 'get' || method === 'head' || method === 'options'

    const retryCount = config._retryCount ?? 0
    if ((networkError || retriableStatus) && idempotent && retryCount < MAX_RETRIES) {
      config._retryCount = retryCount + 1
      const retryAfterHeader = error.response?.headers?.['retry-after']
      const retryAfterMs = retryAfterHeader
        ? Number(retryAfterHeader) * 1000
        : RETRY_BASE_MS * 2 ** retryCount
      await new Promise((resolve) => setTimeout(resolve, retryAfterMs))
      return api.request(config)
    }
    throw error
  },
)

export function getApiErrorMessage(error: unknown, fallback = 'Something went wrong'): string {
  const axiosError = error as AxiosError<ApiErrorBody & { detail?: string | Array<{ msg: string }> }>
  const data = axiosError.response?.data
  if (typeof data?.detail === 'string') return data.detail
  if (Array.isArray(data?.detail) && data.detail[0]?.msg) return data.detail[0].msg
  if (typeof data?.error === 'string') return data.error
  return axiosError.message ?? fallback
}
