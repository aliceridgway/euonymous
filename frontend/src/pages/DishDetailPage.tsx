import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { z } from 'zod'

import { apiFetch } from '../api/client'
import type { DishDetailResponse } from '../api/types'
import { readDomainError, errorMessageFromResponse } from '../lib/apiError'

const nameSchema = z.object({ name: z.string().min(1).max(200) })
const recipeSchema = z.object({
  method: z.string().optional(),
  url: z.string().optional(),
})
const lineSchema = z.object({
  ingredient_name: z.string().min(1).max(200),
  quantity: z.string().optional(),
  unit: z.string().optional(),
})
const editLineSchema = z.object({
  ingredient_name: z.string().optional(),
  quantity: z.string().optional(),
  unit: z.string().optional(),
})

export default function DishDetailPage() {
  const { householdId, dishId } = useParams<{
    householdId: string
    dishId: string
  }>()
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [removeOpen, setRemoveOpen] = useState(false)
  const [removeConfirm, setRemoveConfirm] = useState(false)

  const detailUrl = `/api/v1/households/${householdId}/dishes/${dishId}/`

  const dishQuery = useQuery({
    queryKey: ['dish', householdId, dishId],
    enabled: Boolean(householdId && dishId),
    queryFn: async (): Promise<DishDetailResponse> => {
      const res = await apiFetch(detailUrl)
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
      return res.json() as Promise<DishDetailResponse>
    },
  })

  const invalidateDishes = () => {
    void queryClient.invalidateQueries({ queryKey: ['dishes', householdId] })
    void queryClient.invalidateQueries({ queryKey: ['dish', householdId, dishId] })
  }

  const nameForm = useForm<z.infer<typeof nameSchema>>({
    resolver: zodResolver(nameSchema),
    defaultValues: { name: '' },
  })

  const recipeForm = useForm<z.infer<typeof recipeSchema>>({
    resolver: zodResolver(recipeSchema),
    defaultValues: { method: '', url: '' },
  })

  useEffect(() => {
    if (dishQuery.data) {
      nameForm.reset({ name: dishQuery.data.name })
      recipeForm.reset({
        method: dishQuery.data.recipe.method ?? '',
        url: dishQuery.data.recipe.url ?? '',
      })
    }
  }, [dishQuery.data, nameForm, recipeForm])

  const patchName = useMutation({
    mutationFn: async (name: string) => {
      const res = await apiFetch(detailUrl, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name }),
      })
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
    },
    onSuccess: invalidateDishes,
  })

  const patchRecipe = useMutation({
    mutationFn: async (body: Record<string, string | null | undefined>) => {
      const res = await apiFetch(
        `/api/v1/households/${householdId}/dishes/${dishId}/recipe/`,
        {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        },
      )
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
    },
    onSuccess: invalidateDishes,
  })

  const addLine = useMutation({
    mutationFn: async (payload: z.infer<typeof lineSchema>) => {
      const body: Record<string, unknown> = {
        ingredient_name: payload.ingredient_name,
      }
      if (payload.quantity?.trim()) {
        body.quantity = payload.quantity
      }
      if (payload.unit?.trim()) {
        body.unit = payload.unit
      }
      const res = await apiFetch(
        `/api/v1/households/${householdId}/dishes/${dishId}/recipe-items/`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        },
      )
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
    },
    onSuccess: invalidateDishes,
  })

  const removeDish = useMutation({
    mutationFn: async (confirm: boolean) => {
      const res = await apiFetch(
        `/api/v1/households/${householdId}/dishes/${dishId}/remove/`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({
            confirm_strip_menu_and_schedule: confirm,
          }),
        },
      )
      if (res.status === 409) {
        const err = await readDomainError(res)
        if (err?.code === 'remove_dish_confirmation_required') {
          return { needConfirm: true as const }
        }
        throw new Error(err?.detail ?? 'Remove failed')
      }
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
      return { needConfirm: false as const }
    },
    onSuccess: (data) => {
      if (data.needConfirm) {
        setRemoveConfirm(true)
        return
      }
      void queryClient.invalidateQueries({ queryKey: ['dishes', householdId] })
      void navigate(`/households/${householdId}/repertoire`)
    },
  })

  const lineForm = useForm<z.infer<typeof lineSchema>>({
    resolver: zodResolver(lineSchema),
    defaultValues: { ingredient_name: '', quantity: '', unit: '' },
  })

  if (!householdId || !dishId) return null

  if (dishQuery.isPending) {
    return <p className="text-sm text-slate-600">Loading…</p>
  }
  if (dishQuery.isError || !dishQuery.data) {
    return (
      <p className="text-sm text-red-600">
        {(dishQuery.error as Error).message}
      </p>
    )
  }

  const d = dishQuery.data

  return (
    <section className="flex flex-col gap-8">
      <p>
        <Link
          to={`/households/${householdId}/repertoire`}
          className="text-sm text-blue-600 hover:underline"
        >
          ← Repertoire
        </Link>
      </p>
      <h2 className="text-lg font-semibold text-slate-900">{d.name}</h2>

      <form
        onSubmit={nameForm.handleSubmit((v) => patchName.mutate(v.name))}
        className="flex flex-wrap items-end gap-2"
      >
        <div className="flex flex-col gap-1">
          <label className="text-sm font-medium">Rename</label>
          <input
            className="rounded border border-slate-300 px-3 py-2"
            {...nameForm.register('name')}
          />
        </div>
        <button
          type="submit"
          disabled={patchName.isPending}
          className="rounded bg-slate-800 px-3 py-2 text-sm text-white disabled:opacity-50"
        >
          Save name
        </button>
      </form>
      {patchName.isError && (
        <p className="text-sm text-red-600">
          {(patchName.error as Error).message}
        </p>
      )}

      <form
        onSubmit={recipeForm.handleSubmit((v) => {
          const body: Record<string, string | null> = {}
          if (v.method !== undefined) body.method = v.method || null
          if (v.url !== undefined) body.url = v.url || null
          patchRecipe.mutate(body)
        })}
        className="flex flex-col gap-2"
      >
        <label className="text-sm font-medium">Method</label>
        <textarea
          className="min-h-[5rem] rounded border border-slate-300 px-3 py-2"
          {...recipeForm.register('method')}
        />
        <label className="text-sm font-medium">Recipe URL</label>
        <input
          className="rounded border border-slate-300 px-3 py-2"
          {...recipeForm.register('url')}
        />
        <button
          type="submit"
          disabled={patchRecipe.isPending}
          className="w-fit rounded bg-slate-800 px-3 py-2 text-sm text-white disabled:opacity-50"
        >
          Save recipe
        </button>
      </form>

      <div>
        <h3 className="text-sm font-semibold text-slate-900">Ingredients</h3>
        <ul className="mt-2 flex flex-col gap-3">
          {d.recipe.items.map((item) => (
            <RecipeLineEditor
              key={item.id}
              householdId={householdId}
              item={item}
              onDone={invalidateDishes}
            />
          ))}
        </ul>
      </div>

      <form
        onSubmit={lineForm.handleSubmit((v) =>
          addLine.mutate(v, { onSuccess: () => lineForm.reset() }),
        )}
        className="rounded border border-slate-200 p-4"
      >
        <p className="text-sm font-medium text-slate-800">Add line</p>
        <div className="mt-2 flex flex-wrap gap-2">
          <input
            placeholder="Ingredient"
            className="rounded border px-2 py-1"
            {...lineForm.register('ingredient_name')}
          />
          <input
            placeholder="Quantity (optional)"
            className="rounded border px-2 py-1"
            {...lineForm.register('quantity')}
          />
          <input
            placeholder="Unit"
            className="rounded border px-2 py-1"
            {...lineForm.register('unit')}
          />
          <button
            type="submit"
            disabled={addLine.isPending}
            className="rounded bg-blue-600 px-2 py-1 text-sm text-white"
          >
            Add
          </button>
        </div>
      </form>

      <div className="border-t border-slate-200 pt-4">
        <button
          type="button"
          onClick={() => {
            setRemoveOpen(true)
            setRemoveConfirm(false)
          }}
          className="rounded border border-red-300 bg-red-50 px-3 py-2 text-sm font-medium text-red-900"
        >
          Remove dish…
        </button>
      </div>

      {removeOpen && (
        <div
          className="fixed inset-0 z-50 flex items-center justify-center bg-black/40 p-4"
          role="dialog"
          aria-modal="true"
          aria-labelledby="remove-dish-title"
        >
          <div className="max-w-md rounded-lg bg-white p-6 shadow-lg">
            <h2 id="remove-dish-title" className="text-lg font-semibold">
              Remove dish
            </h2>
            {removeConfirm ? (
              <p className="mt-2 text-sm text-slate-700">
                This dish appears on your schedule or menus. Continuing will remove
                those references, then delete the dish.
              </p>
            ) : (
              <p className="mt-2 text-sm text-slate-700">
                Remove “{d.name}” from the repertoire?
              </p>
            )}
            {removeDish.isError && (
              <p className="mt-2 text-sm text-red-600" role="alert">
                {(removeDish.error as Error).message}
              </p>
            )}
            <div className="mt-4 flex gap-2">
              <button
                type="button"
                disabled={removeDish.isPending}
                onClick={() =>
                  removeDish.mutate(removeConfirm, {
                    onSettled: () => {
                      /* needConfirm handled in onSuccess */
                    },
                  })
                }
                className="rounded bg-red-600 px-3 py-2 text-sm text-white disabled:opacity-50"
              >
                {removeConfirm ? 'Confirm remove' : 'Remove'}
              </button>
              <button
                type="button"
                onClick={() => {
                  setRemoveOpen(false)
                  setRemoveConfirm(false)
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

function RecipeLineEditor({
  householdId,
  item,
  onDone,
}: {
  householdId: string
  item: DishDetailResponse['recipe']['items'][number]
  onDone: () => void
}) {
  const form = useForm<z.infer<typeof editLineSchema>>({
    resolver: zodResolver(editLineSchema),
    defaultValues: {
      ingredient_name: item.ingredient_name,
      quantity:
        item.quantity !== null && item.quantity !== undefined
          ? String(item.quantity)
          : '',
      unit: item.unit ?? '',
    },
  })

  const patchLine = useMutation({
    mutationFn: async (body: Record<string, unknown>) => {
      const res = await apiFetch(
        `/api/v1/households/${householdId}/recipe-items/${item.id}/`,
        {
          method: 'PATCH',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        },
      )
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
    },
    onSuccess: onDone,
  })

  const delLine = useMutation({
    mutationFn: async () => {
      const res = await apiFetch(
        `/api/v1/households/${householdId}/recipe-items/${item.id}/`,
        { method: 'DELETE' },
      )
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
    },
    onSuccess: onDone,
  })

  return (
    <li className="flex flex-col gap-2 rounded border border-slate-100 p-3 sm:flex-row sm:flex-wrap sm:items-end">
      <input
        className="rounded border px-2 py-1 text-sm"
        {...form.register('ingredient_name')}
      />
      <input
        className="rounded border px-2 py-1 text-sm"
        placeholder="Qty"
        {...form.register('quantity')}
      />
      <input
        className="rounded border px-2 py-1 text-sm"
        placeholder="Unit"
        {...form.register('unit')}
      />
      <button
        type="button"
        onClick={() => {
          const v = form.getValues()
          const body: Record<string, unknown> = {}
          if (v.ingredient_name !== undefined) {
            body.ingredient_name = v.ingredient_name
          }
          if (v.quantity !== undefined && v.quantity !== '') {
            body.quantity = v.quantity
          } else {
            body.quantity = null
          }
          if (v.unit !== undefined) {
            body.unit = v.unit || null
          }
          patchLine.mutate(body)
        }}
        disabled={patchLine.isPending}
        className="rounded bg-slate-700 px-2 py-1 text-xs text-white"
      >
        Save
      </button>
      <button
        type="button"
        disabled={delLine.isPending}
        onClick={() => delLine.mutate()}
        className="rounded border border-red-200 px-2 py-1 text-xs text-red-800"
      >
        Delete
      </button>
    </li>
  )
}
