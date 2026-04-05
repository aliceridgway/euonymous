import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useForm } from 'react-hook-form'
import { Link, useParams } from 'react-router-dom'
import { z } from 'zod'
import { zodResolver } from '@hookform/resolvers/zod'

import { apiFetch } from '../api/client'
import type { DishRow } from '../api/types'
import { errorMessageFromResponse } from '../lib/apiError'

const createSchema = z.object({
  name: z.string().min(1, 'Name is required').max(200),
})

type CreateValues = z.infer<typeof createSchema>

export default function RepertoirePage() {
  const { householdId } = useParams<{ householdId: string }>()
  const queryClient = useQueryClient()
  const base = `/api/v1/households/${householdId}/dishes/`

  const dishesQuery = useQuery({
    queryKey: ['dishes', householdId],
    enabled: Boolean(householdId),
    queryFn: async (): Promise<DishRow[]> => {
      const res = await apiFetch(base)
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
      return res.json() as Promise<DishRow[]>
    },
  })

  const createMutation = useMutation({
    mutationFn: async (name: string) => {
      const res = await apiFetch(base, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name }),
      })
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['dishes', householdId] })
    },
  })

  const form = useForm<CreateValues>({
    resolver: zodResolver(createSchema),
    defaultValues: { name: '' },
  })

  if (!householdId) return null

  return (
    <section className="flex flex-col gap-6">
      <h2 className="text-lg font-semibold text-slate-900">Repertoire</h2>

      <form
        onSubmit={form.handleSubmit((v) => {
          createMutation.mutate(v.name, { onSuccess: () => form.reset() })
        })}
        className="flex flex-wrap items-end gap-2"
      >
        <div className="flex flex-col gap-1">
          <label htmlFor="dish-name" className="text-sm font-medium text-slate-800">
            New dish
          </label>
          <input
            id="dish-name"
            className="rounded border border-slate-300 px-3 py-2"
            placeholder="Name"
            {...form.register('name')}
          />
        </div>
        <button
          type="submit"
          disabled={createMutation.isPending}
          className="rounded bg-slate-800 px-3 py-2 text-sm font-medium text-white disabled:opacity-50"
        >
          Add dish
        </button>
      </form>
      {form.formState.errors.name && (
        <p className="text-sm text-red-600">{form.formState.errors.name.message}</p>
      )}
      {createMutation.isError && (
        <p className="text-sm text-red-600" role="alert">
          {(createMutation.error as Error).message}
        </p>
      )}

      {dishesQuery.isPending && (
        <p className="text-sm text-slate-600">Loading dishes…</p>
      )}
      {dishesQuery.isError && (
        <p className="text-sm text-red-600">{(dishesQuery.error as Error).message}</p>
      )}
      <ul className="flex flex-col gap-2">
        {(dishesQuery.data ?? []).map((d) => (
          <li key={d.id}>
            <Link
              to={`/households/${householdId}/repertoire/${d.id}`}
              className="font-medium text-blue-700 hover:underline"
            >
              {d.name}
            </Link>
          </li>
        ))}
      </ul>
      {(dishesQuery.data ?? []).length === 0 && !dishesQuery.isPending && (
        <p className="text-sm text-slate-500">No dishes yet.</p>
      )}
    </section>
  )
}
