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
  /** Selected dishes for day 1, in pick order, with per-dish leftovers flag. */
  const [menuDishes, setMenuDishes] = useState<{ dishId: string; leftovers: boolean }[]>(
    [],
  )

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
      if (menuDishes.length < 1)
        throw new Error('Pick at least one dish for the first day')
      const res = await apiFetch(`/api/v1/households/${householdId}/menus/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: name.trim(),
          days: [
            {
              meals: [
                {
                  mealtime: mealtime.trim() || 'Dinner',
                  dishes: menuDishes.map((r) => ({
                    dish_id: r.dishId,
                    leftovers: r.leftovers,
                  })),
                },
              ],
            },
          ],
        }),
      })
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
      return res.json() as Promise<{ id: string }>
    },
    onSuccess: () => {
      setName('')
      setMenuDishes([])
      void queryClient.invalidateQueries({ queryKey: ['menus', householdId] })
    },
  })

  function toggleDish(id: string) {
    setMenuDishes((prev) =>
      prev.some((r) => r.dishId === id)
        ? prev.filter((r) => r.dishId !== id)
        : [...prev, { dishId: id, leftovers: false }],
    )
  }

  function setDishLeftovers(id: string, leftovers: boolean) {
    setMenuDishes((prev) =>
      prev.map((r) => (r.dishId === id ? { ...r, leftovers } : r)),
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
            {(dishesQuery.data ?? []).map((d) => {
              const row = menuDishes.find((r) => r.dishId === d.id)
              const selected = Boolean(row)
              return (
                <li key={d.id} className="flex flex-wrap items-center gap-2 py-1">
                  <input
                    type="checkbox"
                    checked={selected}
                    onChange={() => toggleDish(d.id)}
                    id={`dish-${d.id}`}
                  />
                  <label htmlFor={`dish-${d.id}`} className="text-sm">
                    {d.name}
                  </label>
                  {selected ? (
                    <label className="flex items-center gap-1 text-xs text-slate-600">
                      <input
                        type="checkbox"
                        checked={row!.leftovers}
                        onChange={(e) => setDishLeftovers(d.id, e.target.checked)}
                      />
                      Leftovers
                    </label>
                  ) : null}
                </li>
              )
            })}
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
