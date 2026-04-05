import { zodResolver } from '@hookform/resolvers/zod'
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query'
import { useState } from 'react'
import { useForm } from 'react-hook-form'
import { Link, useNavigate } from 'react-router-dom'
import { z } from 'zod'

import { apiFetch } from '../api/client'
import type { MeResponse } from '../schemas/auth'
import {
  householdDetailSchema,
  householdRowSchema,
  leaveHouseholdResponseSchema,
  type HouseholdDetail,
  type HouseholdRow,
} from '../schemas/household'
import { readDomainError } from '../lib/apiError'

const createHouseholdSchema = z.object({
  name: z.string().min(1, 'Name is required').max(200),
})

type CreateHouseholdValues = z.infer<typeof createHouseholdSchema>

const inviteSchema = z.object({
  email: z.string().email(),
})

type InviteValues = z.infer<typeof inviteSchema>

export function HouseholdsPanel({ me }: { me: MeResponse }) {
  const navigate = useNavigate()
  const queryClient = useQueryClient()
  const [leaveFor, setLeaveFor] = useState<string | null>(null)
  const [successorId, setSuccessorId] = useState('')

  const householdsQuery = useQuery({
    queryKey: ['households'],
    queryFn: async () => {
      const res = await apiFetch('/api/v1/households/')
      if (!res.ok) throw new Error('Failed to load households')
      const json: unknown = await res.json()
      return z.array(householdRowSchema).parse(json)
    },
  })

  const leaveDetailQuery = useQuery({
    queryKey: ['household', leaveFor],
    enabled: Boolean(leaveFor),
    queryFn: async (): Promise<HouseholdDetail> => {
      const res = await apiFetch(`/api/v1/households/${leaveFor}/`)
      if (!res.ok) throw new Error('Failed to load household')
      const json: unknown = await res.json()
      return householdDetailSchema.parse(json)
    },
  })

  const createMutation = useMutation({
    mutationFn: async (name: string) => {
      const res = await apiFetch('/api/v1/households/', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ name }),
      })
      if (!res.ok) {
        const j: unknown = await res.json().catch(() => ({}))
        const d = (j as { detail?: string }).detail
        throw new Error(typeof d === 'string' ? d : 'Could not create household')
      }
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['households'] })
      void queryClient.invalidateQueries({ queryKey: ['me'] })
    },
  })

  const setPrimaryMutation = useMutation({
    mutationFn: async (householdId: string) => {
      const res = await apiFetch('/api/v1/me/', {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ primary_household_id: householdId }),
      })
      if (!res.ok) {
        const j: unknown = await res.json().catch(() => ({}))
        const d = (j as { detail?: string }).detail
        throw new Error(typeof d === 'string' ? d : 'Could not update primary')
      }
    },
    onSuccess: () => {
      void queryClient.invalidateQueries({ queryKey: ['me'] })
    },
  })

  const leaveMutation = useMutation({
    mutationFn: async ({
      householdId,
      successor_member_id,
    }: {
      householdId: string
      successor_member_id?: string
    }) => {
      const body =
        successor_member_id !== undefined
          ? { successor_member_id }
          : {}
      const res = await apiFetch(`/api/v1/households/${householdId}/leave/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify(body),
      })
      const json: unknown = await res.json().catch(() => ({}))
      if (!res.ok) {
        const d = (json as { detail?: string }).detail
        throw new Error(typeof d === 'string' ? d : 'Leave failed')
      }
      return leaveHouseholdResponseSchema.parse(json)
    },
    onSuccess: (data) => {
      void queryClient.invalidateQueries({ queryKey: ['households'] })
      void queryClient.invalidateQueries({ queryKey: ['me'] })
      setLeaveFor(null)
      setSuccessorId('')
      if (data.primary_household_selection_required) {
        navigate('/households?selectPrimary=1', { replace: true })
      }
    },
  })

  const createForm = useForm<CreateHouseholdValues>({
    resolver: zodResolver(createHouseholdSchema),
    defaultValues: { name: '' },
  })

  const onCreate = createForm.handleSubmit((values) => {
    createMutation.mutate(values.name)
    createForm.reset()
  })

  if (householdsQuery.isPending) {
    return <p className="text-sm text-slate-600">Loading households…</p>
  }
  if (householdsQuery.isError) {
    return (
      <p className="text-sm text-red-600" role="alert">
        {(householdsQuery.error as Error).message}
      </p>
    )
  }

  const rows = householdsQuery.data ?? []

  return (
    <section className="flex flex-col gap-4">
      <h2 className="text-lg font-semibold text-slate-900">Households</h2>
      <p className="text-sm text-slate-600">
        Primary:{' '}
        <span className="font-medium text-slate-800">
          {me.primary_household_id
            ? rows.find((r) => r.id === me.primary_household_id)?.name ?? '(unknown)'
            : 'None set'}
        </span>
      </p>

      <form onSubmit={onCreate} className="flex flex-wrap items-end gap-2">
        <div className="flex flex-col gap-1">
          <label htmlFor="new-hh-name" className="text-sm font-medium text-slate-800">
            New household
          </label>
          <input
            id="new-hh-name"
            className="rounded border border-slate-300 px-3 py-2 text-slate-900"
            placeholder="Name"
            {...createForm.register('name')}
          />
        </div>
        <button
          type="submit"
          disabled={createMutation.isPending}
          className="rounded bg-slate-800 px-3 py-2 text-sm font-medium text-white hover:bg-slate-900 disabled:opacity-50"
        >
          Create
        </button>
      </form>
      {createForm.formState.errors.name && (
        <p className="text-sm text-red-600">{createForm.formState.errors.name.message}</p>
      )}
      {createMutation.isError && (
        <p className="text-sm text-red-600">{(createMutation.error as Error).message}</p>
      )}

      <ul className="flex flex-col gap-3">
        {rows.map((h) => (
          <HouseholdRowCard
            key={h.id}
            h={h}
            me={me}
            onSetPrimary={(id) => setPrimaryMutation.mutate(id)}
            setPrimaryPending={setPrimaryMutation.isPending}
            onLeaveClick={() => {
              setLeaveFor(h.id)
              setSuccessorId('')
            }}
            leaveOpen={leaveFor === h.id}
            leaveDetail={leaveDetailQuery.data}
            leaveDetailPending={leaveDetailQuery.isPending}
            successorId={successorId}
            setSuccessorId={setSuccessorId}
            onConfirmLeave={() => {
              const d = leaveDetailQuery.data
              if (!d) return
              if (d.role === 'owner' && d.other_members.length > 0) {
                if (!successorId) {
                  window.alert('Choose the next owner.')
                  return
                }
                leaveMutation.mutate({
                  householdId: h.id,
                  successor_member_id: successorId,
                })
              } else {
                leaveMutation.mutate({ householdId: h.id })
              }
            }}
            onCancelLeave={() => {
              setLeaveFor(null)
              setSuccessorId('')
            }}
            leavePending={leaveMutation.isPending}
            leaveError={leaveMutation.error as Error | null}
          />
        ))}
      </ul>
      {rows.length === 0 && (
        <p className="text-sm text-slate-500">No households yet. Create one above.</p>
      )}
    </section>
  )
}

function HouseholdRowCard({
  h,
  me,
  onSetPrimary,
  setPrimaryPending,
  onLeaveClick,
  leaveOpen,
  leaveDetail,
  leaveDetailPending,
  successorId,
  setSuccessorId,
  onConfirmLeave,
  onCancelLeave,
  leavePending,
  leaveError,
}: {
  h: HouseholdRow
  me: MeResponse
  onSetPrimary: (id: string) => void
  setPrimaryPending: boolean
  onLeaveClick: () => void
  leaveOpen: boolean
  leaveDetail: HouseholdDetail | undefined
  leaveDetailPending: boolean
  successorId: string
  setSuccessorId: (v: string) => void
  onConfirmLeave: () => void
  onCancelLeave: () => void
  leavePending: boolean
  leaveError: Error | null
}) {
  const queryClient = useQueryClient()
  const inviteMutation = useMutation({
    mutationFn: async ({ email }: { email: string }) => {
      const res = await apiFetch(`/api/v1/households/${h.id}/invitations/`, {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ email }),
      })
      if (!res.ok) {
        const err = await readDomainError(res)
        throw new Error(err?.detail ?? 'Invite failed')
      }
    },
  })

  const inviteForm = useForm<InviteValues>({
    resolver: zodResolver(inviteSchema),
    defaultValues: { email: '' },
  })

  const onInvite = inviteForm.handleSubmit((values) => {
    inviteMutation.mutate(
      { email: values.email },
      {
        onSuccess: () => {
          inviteForm.reset()
          void queryClient.invalidateQueries({ queryKey: ['me'] })
          window.alert('Invitation sent (check console email in dev).')
        },
      },
    )
  })

  const isPrimary = me.primary_household_id === h.id

  return (
    <li className="rounded-lg border border-slate-200 bg-white p-4 shadow-sm">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div>
          <p className="font-medium text-slate-900">{h.name}</p>
          <p className="text-xs text-slate-500 capitalize">{h.role}</p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to={`/households/${h.id}/schedule`}
            className="rounded border border-slate-300 px-2 py-1 text-xs font-medium text-slate-800 hover:bg-slate-50"
          >
            Open
          </Link>
          {!isPrimary && (
            <button
              type="button"
              disabled={setPrimaryPending}
              onClick={() => onSetPrimary(h.id)}
              className="rounded border border-slate-300 px-2 py-1 text-xs font-medium text-slate-800 hover:bg-slate-50 disabled:opacity-50"
            >
              Set primary
            </button>
          )}
          <button
            type="button"
            onClick={onLeaveClick}
            className="rounded border border-amber-200 bg-amber-50 px-2 py-1 text-xs font-medium text-amber-900 hover:bg-amber-100"
          >
            Leave
          </button>
        </div>
      </div>

      {h.role === 'owner' && (
        <form
          onSubmit={onInvite}
          className="mt-3 flex flex-wrap items-end gap-2 border-t border-slate-100 pt-3"
        >
          <input
            type="email"
            placeholder="Invite by email"
            className="min-w-[12rem] flex-1 rounded border border-slate-300 px-2 py-1.5 text-sm"
            {...inviteForm.register('email')}
          />
          <button
            type="submit"
            disabled={inviteMutation.isPending}
            className="rounded bg-blue-600 px-2 py-1.5 text-xs font-medium text-white hover:bg-blue-700 disabled:opacity-50"
          >
            Invite
          </button>
        </form>
      )}

      {leaveOpen && (
        <div className="mt-3 border-t border-slate-100 pt-3">
          {leaveDetailPending && (
            <p className="text-sm text-slate-600">Loading…</p>
          )}
          {leaveDetail &&
            leaveDetail.role === 'owner' &&
            leaveDetail.other_members.length > 0 && (
              <label className="flex flex-col gap-1 text-sm">
                <span className="font-medium text-slate-800">Transfer ownership to</span>
                <select
                  value={successorId}
                  onChange={(e) => setSuccessorId(e.target.value)}
                  className="rounded border border-slate-300 px-2 py-1.5"
                >
                  <option value="">Select member…</option>
                  {leaveDetail.other_members.map((m) => (
                    <option key={m.member_id} value={m.member_id}>
                      {m.email}
                    </option>
                  ))}
                </select>
              </label>
            )}
          {leaveError && (
            <p className="mt-2 text-sm text-red-600">{leaveError.message}</p>
          )}
          <div className="mt-2 flex gap-2">
            <button
              type="button"
              disabled={leavePending || leaveDetailPending}
              onClick={onConfirmLeave}
              className="rounded bg-red-600 px-2 py-1.5 text-xs font-medium text-white hover:bg-red-700 disabled:opacity-50"
            >
              Confirm leave
            </button>
            <button
              type="button"
              onClick={onCancelLeave}
              className="rounded border border-slate-300 px-2 py-1.5 text-xs font-medium text-slate-700"
            >
              Cancel
            </button>
          </div>
        </div>
      )}
    </li>
  )
}
