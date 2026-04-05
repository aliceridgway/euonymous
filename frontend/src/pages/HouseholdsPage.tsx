import { useMutation, useQueryClient } from '@tanstack/react-query'
import { Link, useSearchParams } from 'react-router-dom'

import { HouseholdsPanel } from '../components/HouseholdsPanel'
import { apiFetch } from '../api/client'
import { useAuth } from '../context/AuthContext'

export default function HouseholdsPage() {
  const { me, logout, logoutPending } = useAuth()
  const [params] = useSearchParams()
  const selectPrimary = params.get('selectPrimary') === '1'
  const queryClient = useQueryClient()

  const setPrimaryMutation = useMutation({
    mutationFn: async (householdId: string) => {
      const res = await apiFetch('/api/v1/me/', {
        method: 'PATCH',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({ primary_household_id: householdId }),
      })
      if (!res.ok) {
        throw new Error('Could not set primary household')
      }
    },
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ['me'] })
    },
  })

  if (!me) return null

  return (
    <div className="mx-auto flex min-h-screen max-w-2xl flex-col gap-6 p-8">
      <header className="flex flex-wrap items-start justify-between gap-4">
        <div>
          <h1 className="text-2xl font-semibold text-slate-900">Euonymous</h1>
          <p className="mt-1 text-sm text-slate-600">
            Signed in as{' '}
            <span className="font-medium text-slate-800">{me.email}</span>
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link
            to="/invite"
            className="rounded border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-800 hover:bg-slate-50"
          >
            Accept invite
          </Link>
          <button
            type="button"
            disabled={logoutPending}
            onClick={() => void logout()}
            className="rounded border border-slate-300 bg-white px-3 py-2 text-sm font-medium text-slate-800 hover:bg-slate-50 disabled:opacity-50"
          >
            {logoutPending ? 'Signing out…' : 'Sign out'}
          </button>
        </div>
      </header>

      {selectPrimary && me.memberships.length > 0 && (
        <div
          className="rounded-lg border border-amber-200 bg-amber-50 p-4"
          role="status"
        >
          <p className="text-sm font-medium text-amber-900">
            Choose your primary household
          </p>
          <p className="mt-1 text-sm text-amber-800">
            You left your previous primary household. Pick which home to open by
            default.
          </p>
          <ul className="mt-3 flex flex-col gap-2">
            {me.memberships.map((m) => (
              <li key={m.household_id}>
                <button
                  type="button"
                  disabled={setPrimaryMutation.isPending}
                  onClick={() =>
                    setPrimaryMutation.mutate(m.household_id, {
                      onSuccess: () => {
                        window.history.replaceState(null, '', '/households')
                      },
                    })
                  }
                  className="w-full rounded border border-amber-300 bg-white px-3 py-2 text-left text-sm font-medium text-slate-900 hover:bg-amber-100 disabled:opacity-50"
                >
                  {m.household_name}
                </button>
              </li>
            ))}
          </ul>
        </div>
      )}

      <HouseholdsPanel me={me} />
    </div>
  )
}
