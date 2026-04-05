import { zodResolver } from '@hookform/resolvers/zod'
import { useForm } from 'react-hook-form'
import { Link, Navigate } from 'react-router-dom'

import { useAuth } from '../context/AuthContext'
import { registerFormSchema, type RegisterFormValues } from '../schemas/auth'

export default function RegisterPage() {
  const {
    me,
    bootstrapDone,
    mePending,
    register: registerUser,
    registerPending,
    registerError,
  } = useAuth()

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<RegisterFormValues>({
    resolver: zodResolver(registerFormSchema),
    defaultValues: {
      email: '',
      password: '',
      password_confirm: '',
    },
  })

  const onSubmit = handleSubmit(async (values) => {
    await registerUser(values)
  })

  if (!bootstrapDone || mePending) {
    return (
      <div className="mx-auto flex min-h-screen max-w-md flex-col justify-center p-8">
        <p className="text-center text-sm text-slate-600">Loading session…</p>
      </div>
    )
  }

  if (me) {
    return <Navigate to="/households" replace />
  }

  return (
    <div className="mx-auto flex min-h-screen max-w-md flex-col justify-center gap-6 p-8">
      <header>
        <h1 className="text-2xl font-semibold text-slate-900">Register</h1>
        <p className="mt-1 text-sm text-slate-600">
          Already have an account?{' '}
          <Link to="/login" className="text-blue-600 hover:underline">
            Sign in
          </Link>
        </p>
      </header>

      <form
        onSubmit={onSubmit}
        className="flex flex-col gap-4 rounded-lg border border-slate-200 bg-white p-4 shadow-sm"
      >
        {registerError && (
          <p className="text-sm text-red-600" role="alert">
            {registerError}
          </p>
        )}
        <div className="flex flex-col gap-1">
          <label className="text-sm font-medium text-slate-800" htmlFor="remail">
            Email
          </label>
          <input
            id="remail"
            type="email"
            autoComplete="email"
            {...register('email')}
            className="rounded border border-slate-300 px-3 py-2 text-slate-900"
          />
          {errors.email && (
            <p className="text-sm text-red-600">{errors.email.message}</p>
          )}
        </div>
        <div className="flex flex-col gap-1">
          <label className="text-sm font-medium text-slate-800" htmlFor="rpw">
            Password
          </label>
          <input
            id="rpw"
            type="password"
            autoComplete="new-password"
            {...register('password')}
            className="rounded border border-slate-300 px-3 py-2 text-slate-900"
          />
          {errors.password && (
            <p className="text-sm text-red-600">{errors.password.message}</p>
          )}
        </div>
        <div className="flex flex-col gap-1">
          <label className="text-sm font-medium text-slate-800" htmlFor="rpwc">
            Confirm password
          </label>
          <input
            id="rpwc"
            type="password"
            autoComplete="new-password"
            {...register('password_confirm')}
            className="rounded border border-slate-300 px-3 py-2 text-slate-900"
          />
          {errors.password_confirm && (
            <p className="text-sm text-red-600">
              {errors.password_confirm.message}
            </p>
          )}
        </div>
        <button
          type="submit"
          disabled={registerPending}
          className="rounded bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700 disabled:opacity-50"
        >
          {registerPending ? 'Creating account…' : 'Register'}
        </button>
      </form>
    </div>
  )
}
