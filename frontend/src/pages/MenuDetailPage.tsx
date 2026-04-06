import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { apiFetch } from '../api/client'
import type { DishRow, MenuDetailResponse } from '../api/types'
import { readDomainError, errorMessageFromResponse } from '../lib/apiError'

type MealEdit = {
  mealtime: string
  dishes: { dish_id: string; leftovers: boolean }[]
}
type DayEdit = { meals: MealEdit[] }

function menuToEdit(m: MenuDetailResponse): { name: string; days: DayEdit[] } {
  const days = [...m.days].sort((a, b) => a.position - b.position)
  return {
    name: m.name,
    days: days.map((d) => ({
      meals: d.meals.map((meal) => ({
        mealtime: meal.mealtime,
        dishes: meal.dishes.map((x) => ({
          dish_id: x.id,
          leftovers: x.leftovers,
        })),
      })),
    })),
  }
}

export default function MenuDetailPage() {
  const { householdId, menuId } = useParams<{
    householdId: string
    menuId: string
  }>()
  const queryClient = useQueryClient()
  const [editName, setEditName] = useState('')
  const [editDays, setEditDays] = useState<DayEdit[]>([])
  const [applyOpen, setApplyOpen] = useState(false)
  const [startDate, setStartDate] = useState(
    () => new Date().toISOString().slice(0, 10),
  )
  const [applyError, setApplyError] = useState<string | null>(null)

  const menuUrl = `/api/v1/households/${householdId}/menus/${menuId}/`

  const menuQuery = useQuery({
    queryKey: ['menu', householdId, menuId],
    enabled: Boolean(householdId && menuId),
    queryFn: async (): Promise<MenuDetailResponse> => {
      const res = await apiFetch(menuUrl)
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
      return res.json() as Promise<MenuDetailResponse>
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

  useEffect(() => {
    if (menuQuery.data) {
      const e = menuToEdit(menuQuery.data)
      setEditName(e.name)
      setEditDays(e.days)
    }
  }, [menuQuery.data])

  const saveMutation = useMutation({
    mutationFn: async () => {
      const res = await apiFetch(menuUrl, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          name: editName.trim(),
          days: editDays.map((d) => ({
            meals: d.meals.map((m) => ({
              mealtime: m.mealtime.trim(),
              dishes: m.dishes.map((row) => ({
                dish_id: row.dish_id,
                leftovers: row.leftovers,
              })),
            })),
          })),
        }),
      })
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['menu', householdId, menuId] })
    },
  })

  const applyMutation = useMutation({
    mutationFn: async (overwrite: boolean) => {
      const res = await apiFetch(
        `/api/v1/households/${householdId}/menus/${menuId}/apply/`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            start_date: startDate,
            overwrite_existing: overwrite,
          }),
        },
      )
      if (res.status === 409) {
        const err = await readDomainError(res)
        if (err?.code === 'apply_menu_range_not_empty') {
          return { conflict: true as const, message: err.detail }
        }
        throw new Error(err?.detail ?? 'Apply failed')
      }
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
      return { conflict: false as const }
    },
    onSuccess: (data) => {
      if (data.conflict) {
        setApplyError(data.message)
        return
      }
      setApplyOpen(false)
      setApplyError(null)
      void queryClient.invalidateQueries({ queryKey: ['schedule', householdId] })
    },
  })

  function toggleDishInMeal(
    dayIndex: number,
    mealIndex: number,
    dishId: string,
  ) {
    setEditDays((prev) => {
      const next = structuredClone(prev) as DayEdit[]
      const rows = next[dayIndex].meals[mealIndex].dishes
      if (rows.some((r) => r.dish_id === dishId)) {
        next[dayIndex].meals[mealIndex].dishes = rows.filter((r) => r.dish_id !== dishId)
      } else {
        next[dayIndex].meals[mealIndex].dishes = [
          ...rows,
          { dish_id: dishId, leftovers: false },
        ]
      }
      return next
    })
  }

  function setDishLeftoversInMeal(
    dayIndex: number,
    mealIndex: number,
    dishId: string,
    leftovers: boolean,
  ) {
    setEditDays((prev) => {
      const next = structuredClone(prev) as DayEdit[]
      const rows = next[dayIndex].meals[mealIndex].dishes
      next[dayIndex].meals[mealIndex].dishes = rows.map((r) =>
        r.dish_id === dishId ? { ...r, leftovers } : r,
      )
      return next
    })
  }

  if (!householdId || !menuId) return null
  if (menuQuery.isPending) return <p className="text-sm text-slate-600">Loading…</p>
  if (menuQuery.isError || !menuQuery.data) {
    return (
      <p className="text-sm text-red-600">{(menuQuery.error as Error).message}</p>
    )
  }

  const dishes = dishesQuery.data ?? []

  return (
    <section className="flex flex-col gap-8">
      <p>
        <Link
          to={`/households/${householdId}/menus`}
          className="text-sm text-blue-600 hover:underline"
        >
          ← Menus
        </Link>
      </p>
      <h2 className="text-lg font-semibold text-slate-900">Edit menu</h2>

      <div className="flex flex-col gap-2">
        <label className="text-sm font-medium">Name</label>
        <input
          value={editName}
          onChange={(e) => setEditName(e.target.value)}
          className="max-w-md rounded border border-slate-300 px-3 py-2"
        />
      </div>

      <div className="flex flex-col gap-6">
        {editDays.map((day, di) => (
          <div key={di} className="rounded border border-slate-200 p-4">
            <p className="text-sm font-semibold text-slate-800">Day {di + 1}</p>
            {day.meals.map((meal, mi) => (
              <div key={mi} className="mt-3 border-t border-slate-100 pt-3">
                <input
                  value={meal.mealtime}
                  onChange={(e) => {
                    setEditDays((prev) => {
                      const n = structuredClone(prev) as DayEdit[]
                      n[di].meals[mi].mealtime = e.target.value
                      return n
                    })
                  }}
                  className="mb-2 rounded border px-2 py-1 text-sm"
                />
                <p className="text-xs text-slate-600">Dishes</p>
                <ul className="mt-1 max-h-40 overflow-auto">
                  {dishes.map((d) => {
                    const row = meal.dishes.find((r) => r.dish_id === d.id)
                    const selected = Boolean(row)
                    return (
                      <li key={d.id} className="flex flex-wrap items-center gap-2 py-0.5">
                        <input
                          type="checkbox"
                          checked={selected}
                          onChange={() => toggleDishInMeal(di, mi, d.id)}
                          id={`m${di}-${mi}-${d.id}`}
                        />
                        <label htmlFor={`m${di}-${mi}-${d.id}`} className="text-sm">
                          {d.name}
                        </label>
                        {selected ? (
                          <label className="flex items-center gap-1 text-xs text-slate-600">
                            <input
                              type="checkbox"
                              checked={row!.leftovers}
                              onChange={(e) =>
                                setDishLeftoversInMeal(di, mi, d.id, e.target.checked)
                              }
                            />
                            Leftovers
                          </label>
                        ) : null}
                      </li>
                    )
                  })}
                </ul>
              </div>
            ))}
            <button
              type="button"
              onClick={() => {
                setEditDays((prev) => {
                  const n = structuredClone(prev) as DayEdit[]
                  n[di].meals.push({ mealtime: 'Lunch', dishes: [] })
                  return n
                })
              }}
              className="mt-2 text-sm text-blue-600 hover:underline"
            >
              + Add meal to this day
            </button>
          </div>
        ))}
      </div>

      <button
        type="button"
        disabled={saveMutation.isPending}
        onClick={() => saveMutation.mutate()}
        className="w-fit rounded bg-slate-800 px-3 py-2 text-sm text-white disabled:opacity-50"
      >
        Save changes
      </button>
      {saveMutation.isError && (
        <p className="text-sm text-red-600">{(saveMutation.error as Error).message}</p>
      )}

      <button
        type="button"
        onClick={() => {
          setEditDays((prev) => [
            ...prev,
            { meals: [{ mealtime: 'Dinner', dishes: [] }] },
          ])
        }}
        className="w-fit text-sm text-blue-600 hover:underline"
      >
        + Add day
      </button>

      <div className="border-t border-slate-200 pt-6">
        <h3 className="text-sm font-semibold text-slate-900">Apply to schedule</h3>
        <p className="mt-1 text-sm text-slate-600">
          Copies each menu day to consecutive calendar dates starting on the date you
          pick. Existing meals in that range can block apply unless you overwrite.
        </p>
        <button
          type="button"
          onClick={() => {
            setApplyError(null)
            setApplyOpen(true)
          }}
          className="mt-3 rounded bg-blue-600 px-3 py-2 text-sm text-white"
        >
          Apply menu…
        </button>
      </div>

      {applyOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
          role="dialog"
          aria-modal="true"
        >
          <div className="max-w-md rounded-lg bg-white p-6 shadow-lg">
            <h2 className="text-lg font-semibold">Apply menu</h2>
            <label className="mt-3 flex flex-col gap-1 text-sm">
              <span className="font-medium">Start date</span>
              <input
                type="date"
                value={startDate}
                onChange={(e) => setStartDate(e.target.value)}
                className="rounded border px-2 py-1"
              />
            </label>
            {applyError && (
              <p className="mt-3 text-sm text-amber-800" role="alert">
                {applyError}
              </p>
            )}
            <div className="mt-4 flex flex-wrap gap-2">
              <button
                type="button"
                disabled={applyMutation.isPending}
                onClick={() => {
                  setApplyError(null)
                  applyMutation.mutate(false)
                }}
                className="rounded bg-blue-600 px-3 py-2 text-sm text-white disabled:opacity-50"
              >
                Apply
              </button>
              {applyError && (
                <button
                  type="button"
                  disabled={applyMutation.isPending}
                  onClick={() => applyMutation.mutate(true)}
                  className="rounded bg-amber-600 px-3 py-2 text-sm text-white disabled:opacity-50"
                >
                  Overwrite existing meals
                </button>
              )}
              <button
                type="button"
                onClick={() => {
                  setApplyOpen(false)
                  setApplyError(null)
                }}
                className="rounded border border-slate-300 px-3 py-2 text-sm"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}
    </section>
  )
}
