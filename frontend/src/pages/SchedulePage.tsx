import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { useParams } from 'react-router-dom'
import { z } from 'zod'

import { apiFetch } from '../api/client'
import type { ScheduleDay } from '../api/types'
import { errorMessageFromResponse } from '../lib/apiError'
import { formatScheduleDayLabel } from '../lib/formatScheduleDayLabel'

/** Local calendar date as YYYY-MM-DD (matches `<input type="date">`). */
function localIsoDate(d: Date): string {
  const y = d.getFullYear()
  const m = String(d.getMonth() + 1).padStart(2, '0')
  const day = String(d.getDate()).padStart(2, '0')
  return `${y}-${m}-${day}`
}

function addLocalDays(isoDate: string, days: number): string {
  const [y, m, d] = isoDate.split('-').map(Number)
  const base = new Date(y, m - 1, d)
  base.setDate(base.getDate() + days)
  return localIsoDate(base)
}

const addMealSchema = z.object({
  date: z.string().min(1),
  mealtime: z.string().min(1, 'Mealtime is required').max(200),
  dish_name: z.string().min(1, 'Dish name is required').max(200),
  leftovers: z.boolean().optional().default(false),
})

export default function SchedulePage() {
  const { householdId } = useParams<{ householdId: string }>()
  const queryClient = useQueryClient()

  const today = localIsoDate(new Date())
  const defaultRangeStart = today
  const defaultRangeEnd = addLocalDays(today, 6)

  const [rangeStart, setRangeStart] = useState(defaultRangeStart)
  const [rangeEnd, setRangeEnd] = useState(defaultRangeEnd)

  const scheduleQuery = useQuery({
    queryKey: ['schedule', householdId, rangeStart, rangeEnd],
    enabled: Boolean(householdId && rangeStart && rangeEnd),
    queryFn: async (): Promise<{ days: ScheduleDay[] }> => {
      const q = new URLSearchParams({ start_date: rangeStart, end_date: rangeEnd })
      const res = await apiFetch(
        `/api/v1/households/${householdId}/schedule/?${q.toString()}`,
      )
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
      return res.json() as Promise<{ days: ScheduleDay[] }>
    },
  })

  const addMeal = useMutation({
    mutationFn: async (body: z.infer<typeof addMealSchema>) => {
      const res = await apiFetch(
        `/api/v1/households/${householdId}/schedule/meals/`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        },
      )
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({
        queryKey: ['schedule', householdId],
      })
    },
  })

  const patchMealDishLeftovers = useMutation({
    mutationFn: async ({
      scheduledMealDishId,
      leftovers,
    }: {
      scheduledMealDishId: string
      leftovers: boolean
    }) => {
      const res = await apiFetch(
        `/api/v1/households/${householdId}/schedule/meal-dishes/${scheduledMealDishId}/`,
        {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ leftovers }),
        },
      )
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({
        queryKey: ['schedule', householdId],
      })
    },
  })

  const removeDish = useMutation({
    mutationFn: async ({
      mealId,
      dishId,
    }: {
      mealId: string
      dishId: string
    }) => {
      const res = await apiFetch(
        `/api/v1/households/${householdId}/schedule/meals/${mealId}/dishes/${dishId}/`,
        { method: 'DELETE' },
      )
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({
        queryKey: ['schedule', householdId],
      })
    },
  })

  const form = useForm<z.infer<typeof addMealSchema>>({
    resolver: zodResolver(addMealSchema),
    defaultValues: {
      date: defaultRangeStart,
      mealtime: 'Dinner',
      dish_name: '',
      leftovers: false,
    },
  })

  if (!householdId) return null

  return (
    <section className="flex flex-col gap-6">
      <h2 className="text-lg font-semibold text-slate-900">Schedule</h2>

      <div className="flex flex-wrap items-end gap-3 rounded border border-slate-200 p-4">
        <label className="flex flex-col gap-1 text-sm">
          <span className="font-medium text-slate-800">Start</span>
          <input
            type="date"
            value={rangeStart}
            onChange={(e) => setRangeStart(e.target.value)}
            className="rounded border border-slate-300 px-2 py-1"
          />
        </label>
        <label className="flex flex-col gap-1 text-sm">
          <span className="font-medium text-slate-800">End</span>
          <input
            type="date"
            value={rangeEnd}
            onChange={(e) => setRangeEnd(e.target.value)}
            className="rounded border border-slate-300 px-2 py-1"
          />
        </label>
        <p className="text-xs text-slate-500">
          Inclusive range (max 366 days on the API).
        </p>
      </div>

      <form
        onSubmit={form.handleSubmit((v) => addMeal.mutate(v))}
        className="flex flex-col gap-3 rounded border border-slate-200 p-4"
      >
        <p className="text-sm font-medium text-slate-800">Add meal</p>
        <div className="flex flex-wrap gap-2">
          <input type="date" className="rounded border px-2 py-1" {...form.register('date')} />
          <input
            placeholder="Mealtime (e.g. Dinner)"
            className="rounded border px-2 py-1"
            {...form.register('mealtime')}
          />
          <input
            placeholder="Dish name"
            className="min-w-[10rem] flex-1 rounded border px-2 py-1"
            {...form.register('dish_name')}
          />
          <label className="flex items-center gap-2 text-sm text-slate-700">
            <input type="checkbox" {...form.register('leftovers')} />
            Leftovers
          </label>
          <button
            type="submit"
            disabled={addMeal.isPending}
            className="rounded bg-blue-600 px-3 py-1 text-sm text-white disabled:opacity-50"
          >
            Add
          </button>
        </div>
        {form.formState.errors.mealtime && (
          <p className="text-sm text-red-600">{form.formState.errors.mealtime.message}</p>
        )}
        {form.formState.errors.dish_name && (
          <p className="text-sm text-red-600">{form.formState.errors.dish_name.message}</p>
        )}
        {addMeal.isError && (
          <p className="text-sm text-red-600" role="alert">
            {(addMeal.error as Error).message}
          </p>
        )}
      </form>

      {scheduleQuery.isPending && <p className="text-sm text-slate-600">Loading…</p>}
      {scheduleQuery.isError && (
        <p className="text-sm text-red-600">{(scheduleQuery.error as Error).message}</p>
      )}

      <div className="flex flex-col gap-6">
        {(scheduleQuery.data?.days ?? []).map((day) => (
          <article key={day.date} className="rounded-lg border border-slate-200 p-4">
            <h3 className="font-semibold text-slate-900">
              <time dateTime={day.date}>{formatScheduleDayLabel(day.date)}</time>
            </h3>
            <ul className="mt-2 flex flex-col gap-3">
              {day.meals.map((meal) => (
                <li key={meal.id}>
                  <p className="text-sm font-medium capitalize text-slate-800">
                    {meal.mealtime}
                  </p>
                  <ul className="ml-2 mt-1 flex flex-col gap-1">
                    {meal.dishes.map((dish) => (
                      <li
                        key={dish.scheduled_meal_dish_id}
                        className="flex flex-wrap items-center gap-2 text-sm text-slate-700"
                      >
                        <span>{dish.name}</span>
                        {dish.leftovers ? (
                          <span className="rounded-full bg-amber-100 px-2 py-0.5 text-xs font-medium text-amber-900">
                            Leftovers
                          </span>
                        ) : null}
                        <label
                          className="inline-flex cursor-pointer items-center"
                          title="Leftovers (recipe lines skipped when importing to shopping list)"
                        >
                          <input
                            type="checkbox"
                            className="h-4 w-4 accent-amber-700"
                            checked={dish.leftovers}
                            disabled={patchMealDishLeftovers.isPending}
                            aria-label="Leftovers"
                            onChange={(e) =>
                              patchMealDishLeftovers.mutate({
                                scheduledMealDishId: dish.scheduled_meal_dish_id,
                                leftovers: e.target.checked,
                              })
                            }
                          />
                        </label>
                        <button
                          type="button"
                          disabled={removeDish.isPending}
                          onClick={() =>
                            removeDish.mutate({ mealId: meal.id, dishId: dish.id })
                          }
                          className="text-xs text-red-700 hover:underline"
                        >
                          Remove
                        </button>
                      </li>
                    ))}
                  </ul>
                </li>
              ))}
            </ul>
          </article>
        ))}
      </div>
      {(scheduleQuery.data?.days ?? []).length === 0 && !scheduleQuery.isPending && (
        <p className="text-sm text-slate-500">No meals in this range.</p>
      )}
    </section>
  )
}
