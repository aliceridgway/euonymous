import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { apiFetch } from '../api/client'
import type { DishRow, MenuSummary } from '../api/types'
import { errorMessageFromResponse } from '../lib/apiError'

export default function MenusPage() {
  const { householdId } = useParams<{ householdId: string }>()
  const queryClient = useQueryClient()
  const [name, setName] = useState('')
  const [mealtime, setMealtime] = useState('Dinner')
  const [dishIds, setDishIds] = useState<string[]>([])

  const menusQuery = useQuery({
    queryKey: ['menus', householdId],
    enabled: Boolean(householdId),
    queryFn: async (): Promise<MenuSummary[]> => {
      const res = await apiFetch(`/api/v1/households/${householdId}/menus/`)
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
      return res.json() as Promise<MenuSummary[]>
    },
  })

  const dishesQuery = useQuery({
    queryKey: ['dishes', householdId],
    enabled: Boolean(householdId),
    queryFn: async (): Promise<DishRow[]> => {
      const res = await apiFetch(`/api/v1/households/${householdId}/dishes/`)
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
      return res.json() as Promise<DishRow[]>
    },
  })

  const createMutation = useMutation({
    mutationFn: async () => {
      if (!name.trim()) throw new Error('Menu name is required')
      if (dishIds.length < 1) throw new Error('Pick at least one dish for the first day')
      const res = await apiFetch(`/api/v1/households/${householdId}/menus/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: name.trim(),
          days: [
            {
              meals: [{ mealtime: mealtime.trim() || 'Dinner', dish_ids: dishIds }],
            },
          ],
        }),
      })
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
      return res.json() as Promise<{ id: string }>
    },
    onSuccess: () => {
      setName('')
      setDishIds([])
      void queryClient.invalidateQueries({ queryKey: ['menus', householdId] })
    },
  })

  function toggleDish(id: string) {
    setDishIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : [...prev, id],
    )
  }

  if (!householdId) return null

  return (
    <section className="flex flex-col gap-8">
      <h2 className="text-lg font-semibold text-slate-900">Menus</h2>

      <form
        onSubmit={(e) => {
          e.preventDefault()
          createMutation.mutate()
        }}
        className="flex flex-col gap-4 rounded border border-slate-200 p-4"
      >
        <p className="text-sm font-medium text-slate-800">Create menu (1 day)</p>
        <input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="Menu name"
          className="rounded border border-slate-300 px-3 py-2"
        />
        <input
          value={mealtime}
          onChange={(e) => setMealtime(e.target.value)}
          placeholder="Mealtime"
          className="max-w-xs rounded border border-slate-300 px-3 py-2"
        />
        <fieldset>
          <legend className="text-sm font-medium text-slate-800">Dishes for day 1</legend>
          <ul className="mt-2 max-h-48 overflow-auto rounded border border-slate-100 p-2">
            {(dishesQuery.data ?? []).map((d) => (
              <li key={d.id} className="flex items-center gap-2 py-1">
                <input
                  type="checkbox"
                  checked={dishIds.includes(d.id)}
                  onChange={() => toggleDish(d.id)}
                  id={`dish-${d.id}`}
                />
                <label htmlFor={`dish-${d.id}`} className="text-sm">
                  {d.name}
                </label>
              </li>
            ))}
          </ul>
        </fieldset>
        {createMutation.isError && (
          <p className="text-sm text-red-600" role="alert">
            {(createMutation.error as Error).message}
          </p>
        )}
        <button
          type="submit"
          disabled={createMutation.isPending}
          className="w-fit rounded bg-slate-800 px-3 py-2 text-sm text-white disabled:opacity-50"
        >
          Create menu
        </button>
      </form>

      {menusQuery.isPending && <p className="text-sm text-slate-600">Loading…</p>}
      {menusQuery.isError && (
        <p className="text-sm text-red-600">{(menusQuery.error as Error).message}</p>
      )}
      <ul className="flex flex-col gap-2">
        {(menusQuery.data ?? []).map((m) => (
          <li key={m.id}>
            <Link
              to={`/households/${householdId}/menus/${m.id}`}
              className="font-medium text-blue-700 hover:underline"
            >
              {m.name}
            </Link>
            <span className="ml-2 text-sm text-slate-500">({m.day_count} days)</span>
          </li>
        ))}
      </ul>
    </section>
  )
}
