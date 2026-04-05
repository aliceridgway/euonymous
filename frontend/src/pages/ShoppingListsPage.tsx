import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { Link, useParams } from 'react-router-dom'

import { apiFetch } from '../api/client'
import type { ShoppingListSummary } from '../api/types'
import { errorMessageFromResponse } from '../lib/apiError'

export default function ShoppingListsPage() {
  const { householdId } = useParams<{ householdId: string }>()
  const queryClient = useQueryClient()
  const [name, setName] = useState('')

  const listsQuery = useQuery({
    queryKey: ['shopping-lists', householdId],
    enabled: Boolean(householdId),
    queryFn: async (): Promise<ShoppingListSummary[]> => {
      const res = await apiFetch(`/api/v1/households/${householdId}/shopping-lists/`)
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
      return res.json() as Promise<ShoppingListSummary[]>
    },
  })

  const createMutation = useMutation({
    mutationFn: async () => {
      const res = await apiFetch(`/api/v1/households/${householdId}/shopping-lists/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name: name.trim() }),
      })
      if (!res.ok) throw new Error(await errorMessageFromResponse(res))
    },
    onSuccess: () => {
      setName('')
      void queryClient.invalidateQueries({ queryKey: ['shopping-lists', householdId] })
    },
  })

  if (!householdId) return null

  return (
    <section className="flex flex-col gap-6">
      <h2 className="text-lg font-semibold text-slate-900">Shopping lists</h2>
      <p className="text-sm text-slate-600">
        Items with the same name and unit merge quantities. Importing from the schedule
        is a one-time snapshot — later schedule changes do not update this list.
        Repeating import adds lines again.
      </p>

      <form
        onSubmit={(e) => {
          e.preventDefault()
          createMutation.mutate()
        }}
        className="flex flex-wrap items-end gap-2"
      >
        <input
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="List name (optional)"
          className="rounded border border-slate-300 px-3 py-2"
        />
        <button
          type="submit"
          disabled={createMutation.isPending}
          className="rounded bg-slate-800 px-3 py-2 text-sm text-white disabled:opacity-50"
        >
          New list
        </button>
      </form>
      {createMutation.isError && (
        <p className="text-sm text-red-600">{(createMutation.error as Error).message}</p>
      )}

      {listsQuery.isPending && <p className="text-sm text-slate-600">Loading…</p>}
      {listsQuery.isError && (
        <p className="text-sm text-red-600">{(listsQuery.error as Error).message}</p>
      )}
      <ul className="flex flex-col gap-2">
        {(listsQuery.data ?? []).map((l) => (
          <li key={l.id}>
            <Link
              to={`/households/${householdId}/shopping-lists/${l.id}`}
              className="font-medium text-blue-700 hover:underline"
            >
              {l.name || '(unnamed)'}
            </Link>
            <span className="ml-2 text-sm text-slate-500">{l.item_count} items</span>
          </li>
        ))}
      </ul>
    </section>
  )
}
