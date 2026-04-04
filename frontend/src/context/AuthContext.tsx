import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import {
  createContext,
  useCallback,
  useContext,
  useEffect,
  useMemo,
  useState,
  type ReactNode,
} from 'react'

import {
  apiBaseUrl,
  apiFetch,
  bootstrapSessionRefresh,
  setAccessToken,
} from '../api/client'
import {
  loginResponseSchema,
  meResponseSchema,
  type LoginFormValues,
  type MeResponse,
} from '../schemas/auth'

type AuthContextValue = {
  me: MeResponse | undefined
  meError: boolean
  mePending: boolean
  login: (values: LoginFormValues) => Promise<void>
  loginPending: boolean
  loginError: string | null
  logout: () => Promise<void>
  logoutPending: boolean
  bootstrapDone: boolean
}

const AuthContext = createContext<AuthContextValue | null>(null)

export function AuthProvider({ children }: { children: ReactNode }) {
  const queryClient = useQueryClient()
  const [sessionReady, setSessionReady] = useState(false)

  useEffect(() => {
    let cancelled = false
    void bootstrapSessionRefresh().finally(() => {
      if (!cancelled) {
        setSessionReady(true)
      }
    })
    return () => {
      cancelled = true
    }
  }, [])

  const meQuery = useQuery({
    queryKey: ['me'],
    enabled: sessionReady,
    queryFn: async () => {
      const res = await apiFetch('/api/v1/me/')
      if (!res.ok) {
        throw new Error('unauthorized')
      }
      const json: unknown = await res.json()
      return meResponseSchema.parse(json)
    },
    retry: false,
    staleTime: 60_000,
  })

  const bootstrapDone = sessionReady && !meQuery.isPending

  const loginMutation = useMutation({
    mutationFn: async (values: LoginFormValues) => {
      const res = await fetch(`${apiBaseUrl()}/api/v1/auth/login/`, {
        method: 'POST',
        credentials: 'include',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          email: values.email,
          password: values.password,
        }),
      })
      const json: unknown = await res.json().catch(() => ({}))
      if (!res.ok) {
        const detail = (json as { detail?: string | string[] }).detail
        const message =
          typeof detail === 'string'
            ? detail
            : Array.isArray(detail) && typeof detail[0] === 'string'
              ? detail[0]
              : 'Login failed'
        throw new Error(message)
      }
      const parsed = loginResponseSchema.parse(json)
      setAccessToken(parsed.access)
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['me'] })
    },
  })

  const logoutMutation = useMutation({
    mutationFn: async () => {
      await fetch(`${apiBaseUrl()}/api/v1/auth/logout/`, {
        method: 'POST',
        credentials: 'include',
      })
      setAccessToken(null)
    },
    onSuccess: () => {
      queryClient.removeQueries({ queryKey: ['me'] })
    },
  })

  const login = useCallback(
    async (values: LoginFormValues) => {
      await loginMutation.mutateAsync(values)
    },
    [loginMutation],
  )

  const logout = useCallback(async () => {
    await logoutMutation.mutateAsync()
  }, [logoutMutation])

  const value = useMemo<AuthContextValue>(
    () => ({
      me: meQuery.data,
      meError: meQuery.isError,
      mePending: meQuery.isPending,
      login,
      loginPending: loginMutation.isPending,
      loginError: loginMutation.error?.message ?? null,
      logout,
      logoutPending: logoutMutation.isPending,
      bootstrapDone,
    }),
    [
      bootstrapDone,
      login,
      loginMutation.error?.message,
      loginMutation.isPending,
      logout,
      logoutMutation.isPending,
      meQuery.data,
      meQuery.isError,
      meQuery.isPending,
    ],
  )

  return <AuthContext.Provider value={value}>{children}</AuthContext.Provider>
}

export function useAuth(): AuthContextValue {
  const ctx = useContext(AuthContext)
  if (!ctx) {
    throw new Error('useAuth must be used within AuthProvider')
  }
  return ctx
}
