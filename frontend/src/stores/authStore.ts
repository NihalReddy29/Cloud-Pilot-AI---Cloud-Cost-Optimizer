import { create } from 'zustand'
import { persist } from 'zustand/middleware'
import { api } from '../lib/api'
import type { AuthResponse, UserProfile } from '../types/api'

export type RegisterPayload = {
  email: string
  password: string
  fullName: string
  organizationName: string
  organizationSlug: string
}

type AuthState = {
  user: UserProfile | null
  accessToken: string | null
  refreshToken: string | null
  login: (email: string, password: string) => Promise<void>
  register: (payload: RegisterPayload) => Promise<void>
  logout: () => void
  hydrateTokens: () => void
}

function applyAuthResponse(set: (partial: Partial<AuthState>) => void, data: AuthResponse) {
  localStorage.setItem('cp_access_token', data.tokens.access_token)
  set({
    user: data.user,
    accessToken: data.tokens.access_token,
    refreshToken: data.tokens.refresh_token,
  })
}

export const useAuthStore = create<AuthState>()(
  persist(
    (set, get) => ({
      user: null,
      accessToken: null,
      refreshToken: null,

      hydrateTokens: () => {
        const { accessToken } = get()
        if (accessToken) {
          localStorage.setItem('cp_access_token', accessToken)
        }
      },

      login: async (email, password) => {
        const { data } = await api.post<AuthResponse>('/auth/login', { email, password })
        applyAuthResponse(set, data)
      },

      register: async (payload) => {
        const { data } = await api.post<AuthResponse>('/auth/register', {
          email: payload.email,
          password: payload.password,
          full_name: payload.fullName,
          organization_name: payload.organizationName,
          organization_slug: payload.organizationSlug,
        })
        applyAuthResponse(set, data)
      },

      logout: () => {
        localStorage.removeItem('cp_access_token')
        set({ user: null, accessToken: null, refreshToken: null })
      },
    }),
    {
      name: 'cp-auth',
      partialize: (s) => ({
        user: s.user,
        accessToken: s.accessToken,
        refreshToken: s.refreshToken,
      }),
      onRehydrateStorage: () => (state) => {
        if (state?.accessToken) {
          localStorage.setItem('cp_access_token', state.accessToken)
        }
      },
    },
  ),
)
