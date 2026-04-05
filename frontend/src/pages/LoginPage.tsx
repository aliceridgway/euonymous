import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Link, Navigate, useLocation } from 'react-router-dom'

import { useAuth } from '../context/AuthContext'
import { loginFormSchema, type LoginFormValues } from '../schemas/auth'

export default function LoginPage() {
  const { me, bootstrapDone, mePending, login, loginPending, loginError } =
    useAuth()
  const location = useLocation()
  const from =
    (location.state as { from?: string } | null)?.from ?? '/households'

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<LoginFormValues>({
    resolver: zodResolver(loginFormSchema),
    defaultValues: { email: '', password: '' },
  })

  const onSubmit = handleSubmit(async (values) => {
    await login(values)
  })

  if (!bootstrapDone || mePending) {
    return (
      <div className="mx-auto flex min-h-screen max-w-md flex-col justify-center p-8">
        <p className="text-center text-sm text-slate-600">Loading session…</p>
      </div>
    )
  }

  if (me) {
    return <Navigate to={from} replace />
  }

  return (
    <div className="mx-auto flex min-h-screen max-w-md flex-col justify-center gap-6 p-8">
      <header>
        <h1 className="text-2xl font-semibold text-slate-900">Sign in</h1>
        <p className="mt-1 text-sm text-slate-600">
          <Link to="/register" className="text-blue-600 hover:underline">
            Create an account
          </Link>
          {' · '}
          <Link to="/invite" className="text-blue-600 hover:underline">
            Accept invitation
          </Link>
        </p>
      </header>

      <form
        onSubmit={onSubmit}
        className="flex flex-col gap-4 rounded-lg border border-slate-200 bg-white p-4 shadow-sm"
      >
        {loginError && (
          <p className="text-sm text-red-600" role="alert">
            {loginError}
          </p>
        )}
        <div className="flex flex-col gap-1">
          <label className="text-sm font-medium text-slate-800" htmlFor="email">
            Email
          </label>
          <input
            id="email"
            type="email"
            autoComplete="email"
            {...register('email')}
            className="rounded border border-slate-300 px-3 py-2 text-slate-900 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
          />
          {errors.email && (
            <p className="text-sm text-red-600" role="alert">
              {errors.email.message}
            </p>
          )}
        </div>
        <div className="flex flex-col gap-1">
          <label
            className="text-sm font-medium text-slate-800"
            htmlFor="password"
          >
            Password
          </label>
          <input
            id="password"
            type="password"
            autoComplete="current-password"
            {...register('password')}
            className="rounded border border-slate-300 px-3 py-2 text-slate-900 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
          />
          {errors.password && (
            <p className="text-sm text-red-600" role="alert">
              {errors.password.message}
            </p>
          )}
        </div>
        <button
          type="submit"
          disabled={loginPending}
          className="rounded bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
        >
          {loginPending ? 'Signing in…' : 'Sign in'}
        </button>
      </form>
    </div>
  )
}
