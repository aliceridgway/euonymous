import { Link, NavLink, Navigate, Outlet, useParams } from 'react-router-dom'

import { useAuth } from '../context/AuthContext'

const navCls = ({ isActive }: { isActive: boolean }) =>
  `rounded px-3 py-2 text-sm font-medium ${
    isActive
      ? 'bg-slate-900 text-white'
      : 'text-slate-700 hover:bg-slate-100'
  }`

export default function HouseholdLayout() {
  const { householdId } = useParams<{ householdId: string }>()
  const { me } = useAuth()

  if (!householdId || !me) {
    return <Navigate to="/households" replace />
  }

  const member = me.memberships.find((m) => m.household_id === householdId)
  if (!member) {
    return <Navigate to="/households" replace />
  }

  const isPrimary = me.primary_household_id === householdId
  const base = `/households/${householdId}`

  return (
    <div className="mx-auto flex min-h-screen max-w-5xl flex-col gap-6 p-6">
      <header className="flex flex-wrap items-start justify-between gap-4 border-b border-slate-200 pb-4">
        <div>
          <Link
            to="/households"
            className="text-sm text-blue-600 hover:underline"
          >
            ← All households
          </Link>
          <p className="mt-2 text-xs font-medium uppercase tracking-wide text-slate-500">
            Household
          </p>
          <h1 className="text-xl font-semibold text-slate-900">
            {member.household_name}
          </h1>
          <p className="mt-1 text-sm text-slate-600 capitalize">
            {member.role}
            {isPrimary && (
              <span className="ml-2 rounded bg-emerald-100 px-2 py-0.5 text-xs font-medium text-emerald-900">
                Primary
              </span>
            )}
          </p>
        </div>
        <nav className="flex flex-wrap gap-1" aria-label="Household sections">
          <NavLink to={`${base}/schedule`} className={navCls} end={false}>
            Schedule
          </NavLink>
          <NavLink to={`${base}/repertoire`} className={navCls}>
            Repertoire
          </NavLink>
          <NavLink to={`${base}/menus`} className={navCls}>
            Menus
          </NavLink>
          <NavLink to={`${base}/shopping-lists`} className={navCls}>
            Shopping
          </NavLink>
        </nav>
      </header>
      <Outlet />
    </div>
  )
}
