import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useEffect, useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, useNavigate, useParams } from 'react-router-dom'
import { z } from 'zod'

import { apiFetch } from '../api/client'
import type { ShoppingListDetailResponse } from '../api/types'
import { errorMessageFromResponse } from '../lib/apiError'

const addItemSchema = z.object({
  name: z.string().min(1).max(200),
  quantity: z.string().optional(),
  unit: z.string().optional(),
})

const patchListSchema = z.object({
  name: z.string().min(0).max(200),
})

export default function ShoppingListDetailPage() {
  const { householdId, listId } = useParams<{
    householdId: string
    listId: string
  }>()
  const queryClient = useQueryClient()
  const navigate = useNavigate()
  const [importStart, setImportStart] = useState(
    () => new Date().toISOString().slice(0, 10),
  )
  const [importEnd, setImportEnd] = useState(
    () => new Date().toISOString().slice(0, 10),
  )
  const [toast, setToast] = useState<string | null>(null)

  const detailUrl = `/api/v1/households/${householdId}/shopping-lists/${listId}/`

  const listQuery = useQuery({
    queryKey: ['shopping-list', householdId, listId],
    enabled: Boolean(householdId && listId),
    queryFn: async (): Promise<ShoppingListDetailResponse> => {
      const res = await apiFetch(detailUrl)
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
      return res.json() as Promise<ShoppingListDetailResponse>
    },
  })

  const invalidate = () => {
    void queryClient.invalidateQueries({
      queryKey: ['shopping-list', householdId, listId],
    })
    void queryClient.invalidateQueries({ queryKey: ['shopping-lists', householdId] })
  }

  const renameMutation = useMutation({
    mutationFn: async (name: string) => {
      const res = await apiFetch(detailUrl, {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name }),
      })
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
    },
    onSuccess: invalidate,
  })

  const deleteListMutation = useMutation({
    mutationFn: async () => {
      const res = await apiFetch(detailUrl, { method: 'DELETE' })
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['shopping-lists', householdId] })
    },
  })

  const addItemMutation = useMutation({
    mutationFn: async (body: Record<string, unknown>) => {
      const res = await apiFetch(
        `/api/v1/households/${householdId}/shopping-lists/${listId}/items/`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(body),
        },
      )
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
    },
    onSuccess: () => {
      setToast('List updated (matching name + unit lines may have merged).')
      invalidate()
    },
  })

  const importMutation = useMutation({
    mutationFn: async () => {
      const res = await apiFetch(
        `/api/v1/households/${householdId}/shopping-lists/${listId}/import-schedule/`,
        {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ start_date: importStart, end_date: importEnd }),
        },
      )
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
    },
    onSuccess: () => {
      setToast('Imported from schedule.')
      invalidate()
    },
  })

  const renameForm = useForm<z.infer<typeof patchListSchema>>({
    resolver: zodResolver(patchListSchema),
    defaultValues: { name: '' },
  })

  useEffect(() => {
    if (listQuery.data) {
      renameForm.reset({ name: listQuery.data.name })
    }
  }, [listQuery.data, renameForm])

  const addForm = useForm<z.infer<typeof addItemSchema>>({
    resolver: zodResolver(addItemSchema),
    defaultValues: { name: '', quantity: '', unit: '' },
  })

  if (!householdId || !listId) return null
  if (listQuery.isPending) return <p className="text-sm text-slate-600">Loading…</p>
  if (listQuery.isError || !listQuery.data) {
    return (
      <p className="text-sm text-red-600">{(listQuery.error as Error).message}</p>
    )
  }

  const list = listQuery.data

  return (
    <section className="flex flex-col gap-8">
      <p>
        <Link
          to={`/households/${householdId}/shopping-lists`}
          className="text-sm text-blue-600 hover:underline"
        >
          ← Shopping lists
        </Link>
      </p>

      {toast && (
        <p className="rounded bg-emerald-50 px-3 py-2 text-sm text-emerald-900" role="status">
          {toast}
          <button
            type="button"
            className="ml-2 underline"
            onClick={() => setToast(null)}
          >
            Dismiss
          </button>
        </p>
      )}

      <h2 className="text-lg font-semibold text-slate-900">
        {list.name || 'Shopping list'}
      </h2>

      <form
        onSubmit={renameForm.handleSubmit((v) => renameMutation.mutate(v.name))}
        className="flex flex-wrap items-end gap-2"
      >
        <input
          className="rounded border px-2 py-1"
          {...renameForm.register('name')}
        />
        <button
          type="submit"
          disabled={renameMutation.isPending}
          className="rounded bg-slate-700 px-2 py-1 text-sm text-white"
        >
          Rename
        </button>
      </form>

      <div className="rounded border border-slate-200 p-4">
        <p className="text-sm font-medium text-slate-800">Import from schedule</p>
        <p className="mt-1 text-xs text-slate-600">
          Inclusive dates. Omits quantity on recipe lines defaults to 1 in the list.
        </p>
        <div className="mt-2 flex flex-wrap gap-2">
          <input
            type="date"
            value={importStart}
            onChange={(e) => setImportStart(e.target.value)}
            className="rounded border px-2 py-1"
          />
          <input
            type="date"
            value={importEnd}
            onChange={(e) => setImportEnd(e.target.value)}
            className="rounded border px-2 py-1"
          />
          <button
            type="button"
            disabled={importMutation.isPending}
            onClick={() => importMutation.mutate()}
            className="rounded bg-blue-600 px-3 py-1 text-sm text-white disabled:opacity-50"
          >
            Import
          </button>
        </div>
        {importMutation.isError && (
          <p className="mt-2 text-sm text-red-600">
            {(importMutation.error as Error).message}
          </p>
        )}
      </div>

      <form
        onSubmit={addForm.handleSubmit((v) => {
          const body: Record<string, unknown> = { name: v.name }
          if (v.quantity?.trim()) body.quantity = v.quantity
          if (v.unit?.trim()) body.unit = v.unit
          addItemMutation.mutate(body, { onSuccess: () => addForm.reset() })
        })}
        className="flex flex-wrap gap-2 rounded border border-slate-100 p-3"
      >
        <input placeholder="Item" {...addForm.register('name')} className="rounded border px-2 py-1" />
        <input
          placeholder="Qty (default 1)"
          {...addForm.register('quantity')}
          className="w-24 rounded border px-2 py-1"
        />
        <input placeholder="Unit" {...addForm.register('unit')} className="rounded border px-2 py-1" />
        <button
          type="submit"
          disabled={addItemMutation.isPending}
          className="rounded bg-slate-800 px-2 py-1 text-sm text-white"
        >
          Add
        </button>
      </form>

      <ul className="flex flex-col gap-4">
        {list.items.map((item) => (
          <ShoppingItemRow
            key={item.id}
            householdId={householdId}
            item={item}
            onDone={() => {
              setToast('List updated.')
              invalidate()
            }}
          />
        ))}
      </ul>

      <button
        type="button"
        disabled={deleteListMutation.isPending}
        onClick={() => {
          if (window.confirm('Delete this list and all its items?')) {
            deleteListMutation.mutate(undefined, {
              onSuccess: () => {
                navigate(`/households/${householdId}/shopping-lists`)
              },
            })
          }
        }}
        className="w-fit rounded border border-red-300 px-3 py-2 text-sm text-red-800"
      >
        Delete list
      </button>
    </section>
  )
}

function ShoppingItemRow({
  householdId,
  item,
  onDone,
}: {
  householdId: string
  item: ShoppingListDetailResponse['items'][number]
  onDone: () => void
}) {
  const [qty, setQty] = useState(String(item.quantity))
  const [unit, setUnit] = useState(item.unit ?? '')
  const [nm, setNm] = useState(item.name)

  const patchMutation = useMutation({
    mutationFn: async (body: Record<string, unknown>) => {
      const res = await apiFetch(
        `/api/v1/households/${householdId}/shopping-list-items/${item.id}/`,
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

  const delMutation = useMutation({
    mutationFn: async () => {
      const res = await apiFetch(
        `/api/v1/households/${householdId}/shopping-list-items/${item.id}/`,
        { method: 'DELETE' },
      )
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
    },
    onSuccess: onDone,
  })

  return (
    <li className="flex flex-wrap items-end gap-2 rounded border border-slate-100 p-3">
      <input
        value={nm}
        onChange={(e) => setNm(e.target.value)}
        className="flex-1 rounded border px-2 py-1 text-sm"
      />
      <input
        value={qty}
        onChange={(e) => setQty(e.target.value)}
        className="w-24 rounded border px-2 py-1 text-sm"
      />
      <input
        value={unit}
        onChange={(e) => setUnit(e.target.value)}
        className="w-28 rounded border px-2 py-1 text-sm"
      />
      <button
        type="button"
        disabled={patchMutation.isPending}
        onClick={() => {
          const body: Record<string, unknown> = {
            name: nm,
            quantity: qty,
            unit: unit || null,
          }
          patchMutation.mutate(body)
        }}
        className="rounded bg-slate-700 px-2 py-1 text-xs text-white"
      >
        Save
      </button>
      <button
        type="button"
        disabled={delMutation.isPending}
        onClick={() => delMutation.mutate()}
        className="text-xs text-red-700 hover:underline"
      >
        Remove
      </button>
    </li>
  )
}
