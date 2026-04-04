import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQueryClient } from '@tanstack/react-query'
import { useCallback, useMemo, useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, useSearchParams } from 'react-router-dom'

import { apiFetch } from '../api/client'
import { useAuth } from '../context/AuthContext'
import {
  loginFormSchema,
  registerFormSchema,
  type LoginFormValues,
  type RegisterFormValues,
} from '../schemas/auth'
import { acceptInvitationResponseSchema } from '../schemas/household'

export default function InvitePage() {
  const queryClient = useQueryClient()
  const [searchParams] = useSearchParams()
  const tokenFromUrl = searchParams.get('token') ?? ''
  const [manualToken, setManualToken] = useState('')
  const token = (tokenFromUrl || manualToken).trim()

  const {
    me,
    bootstrapDone,
    mePending,
    login,
    loginPending,
    loginError,
    register,
    registerPending,
    registerError,
  } = useAuth()

  const [mode, setMode] = useState<'login' | 'register'>('login')

  const loginForm = useForm<LoginFormValues>({
    resolver: zodResolver(loginFormSchema),
    defaultValues: { email: '', password: '' },
  })

  const registerForm = useForm<RegisterFormValues>({
    resolver: zodResolver(registerFormSchema),
    defaultValues: { email: '', password: '', password_confirm: '' },
  })

  const acceptMutation = useMutation({
    mutationFn: async () => {
      const res = await apiFetch('/api/v1/invitations/accept/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ token }),
      })
      const json: unknown = await res.json().catch(() => ({}))
      if (!res.ok) {
        const d = (json as { detail?: string }).detail
        throw new Error(typeof d === 'string' ? d : 'Could not accept invitation')
      }
      return acceptInvitationResponseSchema.parse(json)
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['me'] })
      void queryClient.invalidateQueries({ queryKey: ['households'] })
    },
  })

  const onLogin = loginForm.handleSubmit(async (values) => {
    await login(values)
  })

  const onRegister = registerForm.handleSubmit(async (values) => {
    await register(values)
  })

  const onAccept = useCallback(() => {
    if (!token) return
    void acceptMutation.mutateAsync()
  }, [acceptMutation, token])

  const ready = useMemo(
    () => bootstrapDone && !mePending,
    [bootstrapDone, mePending],
  )

  if (!ready) {
    return (
      <div className="mx-auto flex min-h-screen max-w-md flex-col justify-center p-8">
        <p className="text-center text-sm text-slate-600">Loading…</p>
      </div>
    )
  }

  return (
    <div className="mx-auto flex min-h-screen max-w-md flex-col justify-center gap-6 p-8">
      <header>
        <h1 className="text-2xl font-semibold text-slate-900">Accept invitation</h1>
        <p className="mt-2 text-sm text-slate-600">
          Join a household using the link from your email, or paste the token below.
        </p>
      </header>

      {!tokenFromUrl && (
        <label className="flex flex-col gap-1">
          <span className="text-sm font-medium text-slate-800">Invitation token</span>
          <textarea
            value={manualToken}
            onChange={(e) => setManualToken(e.target.value)}
            rows={3}
            className="rounded border border-slate-300 px-3 py-2 font-mono text-sm text-slate-900"
            placeholder="Paste token from email"
          />
        </label>
      )}

      {!me && (
        <div className="flex flex-col gap-4 rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
          <div className="flex gap-2">
            <button
              type="button"
              onClick={() => setMode('login')}
              className={`rounded px-3 py-1.5 text-sm font-medium ${
                mode === 'login'
                  ? 'bg-slate-900 text-white'
                  : 'bg-slate-100 text-slate-700'
              }`}
            >
              Sign in
            </button>
            <button
              type="button"
              onClick={() => setMode('register')}
              className={`rounded px-3 py-1.5 text-sm font-medium ${
                mode === 'register'
                  ? 'bg-slate-900 text-white'
                  : 'bg-slate-100 text-slate-700'
              }`}
            >
              Create account
            </button>
          </div>

          {mode === 'login' ? (
            <form onSubmit={onLogin} className="flex flex-col gap-3">
              {loginError && (
                <p className="text-sm text-red-600" role="alert">
                  {loginError}
                </p>
              )}
              <input
                type="email"
                autoComplete="email"
                placeholder="Email"
                className="rounded border border-slate-300 px-3 py-2 text-slate-900"
                {...loginForm.register('email')}
              />
              {loginForm.formState.errors.email && (
                <p className="text-sm text-red-600">
                  {loginForm.formState.errors.email.message}
                </p>
              )}
              <input
                type="password"
                autoComplete="current-password"
                placeholder="Password"
                className="rounded border border-slate-300 px-3 py-2 text-slate-900"
                {...loginForm.register('password')}
              />
              <button
                type="submit"
                disabled={loginPending}
                className="rounded bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
              >
                {loginPending ? 'Signing in…' : 'Sign in'}
              </button>
            </form>
          ) : (
            <form onSubmit={onRegister} className="flex flex-col gap-3">
              {registerError && (
                <p className="text-sm text-red-600" role="alert">
                  {registerError}
                </p>
              )}
              <input
                type="email"
                autoComplete="email"
                placeholder="Email"
                className="rounded border border-slate-300 px-3 py-2 text-slate-900"
                {...registerForm.register('email')}
              />
              <input
                type="password"
                autoComplete="new-password"
                placeholder="Password (min 8)"
                className="rounded border border-slate-300 px-3 py-2 text-slate-900"
                {...registerForm.register('password')}
              />
              <input
                type="password"
                autoComplete="new-password"
                placeholder="Confirm password"
                className="rounded border border-slate-300 px-3 py-2 text-slate-900"
                {...registerForm.register('password_confirm')}
              />
              <button
                type="submit"
                disabled={registerPending}
                className="rounded bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
              >
                {registerPending ? 'Creating…' : 'Create account'}
              </button>
            </form>
          )}
        </div>
      )}

      {me && (
        <div className="flex flex-col gap-3">
          <p className="text-sm text-slate-600">
            Signed in as <span className="font-medium">{me.email}</span>
          </p>
          {!token && (
            <p className="text-sm text-amber-800">Add a token above to continue.</p>
          )}
          {token && (
            <>
              <button
                type="button"
                disabled={acceptMutation.isPending}
                onClick={() => void onAccept()}
                className="rounded bg-emerald-600 px-3 py-2 text-sm font-medium text-white hover:bg-emerald-700 disabled:opacity-50"
              >
                {acceptMutation.isPending ? 'Accepting…' : 'Accept invitation'}
              </button>
              {acceptMutation.isSuccess && (
                <p className="text-sm text-emerald-800" role="status">
                  Joined household.{' '}
                  {acceptMutation.data.membership_created
                    ? 'Welcome!'
                    : 'You were already a member.'}{' '}
                  <Link to="/" className="font-medium underline">
                    Go home
                  </Link>
                </p>
              )}
              {acceptMutation.isError && (
                <p className="text-sm text-red-600" role="alert">
                  {acceptMutation.error.message}
                </p>
              )}
            </>
          )}
        </div>
      )}

      <p className="text-center text-sm">
        <Link to="/" className="text-blue-600 hover:underline">
          Back to home
        </Link>
      </p>
    </div>
  )
}
