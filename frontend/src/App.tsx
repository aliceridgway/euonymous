import { zodResolver } from '@hookform/resolvers/zod'
import { useQuery } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { z } from 'zod'

const stubFormSchema = z.object({
  label: z.string().min(1, 'Enter a label (try submitting empty to see validation)'),
})

type StubFormValues = z.infer<typeof stubFormSchema>

export default function App() {
  const stubQuery = useQuery({
    queryKey: ['stub'],
    queryFn: async () => ({ status: 'ok' as const }),
  })

  const {
    register,
    handleSubmit,
    formState: { errors },
  } = useForm<StubFormValues>({
    resolver: zodResolver(stubFormSchema),
    defaultValues: { label: '' },
  })

  return (
    <div className="mx-auto flex min-h-screen max-w-md flex-col justify-center gap-6 p-8">
      <header>
        <h1 className="text-2xl font-semibold text-slate-900">Euonymous — Phase 0 stub</h1>
        <p className="mt-1 text-sm text-slate-600">
          TanStack Query:{' '}
          <span className="font-medium text-emerald-700">
            {stubQuery.isPending && 'loading'}
            {stubQuery.isSuccess && `loaded (${stubQuery.data.status})`}
            {stubQuery.isError && 'error'}
          </span>
        </p>
      </header>

      <form
        onSubmit={handleSubmit(() => {
          /* no-op; validation demo only */
        })}
        className="flex flex-col gap-3 rounded-lg border border-slate-200 bg-white p-4 shadow-sm"
      >
        <label className="text-sm font-medium text-slate-800" htmlFor="label">
          Label (React Hook Form + Zod)
        </label>
        <input
          id="label"
          type="text"
          {...register('label')}
          placeholder="Leave empty and submit"
          className="rounded border border-slate-300 px-3 py-2 text-slate-900 outline-none focus:border-blue-500 focus:ring-1 focus:ring-blue-500"
        />
        {errors.label && (
          <p className="text-sm text-red-600" role="alert">
            {errors.label.message}
          </p>
        )}
        <button
          type="submit"
          className="rounded bg-blue-600 px-3 py-2 text-sm font-medium text-white hover:bg-blue-700"
        >
          Submit
        </button>
      </form>
    </div>
  )
}
