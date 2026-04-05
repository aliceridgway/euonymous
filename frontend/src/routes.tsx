import { Navigate, Route, Routes } from 'react-router-dom'

import { useAuth } from './context/AuthContext'
import HouseholdLayout from './layouts/HouseholdLayout'
import { RequireAuth } from './components/RequireAuth'
import DishDetailPage from './pages/DishDetailPage'
import HouseholdsPage from './pages/HouseholdsPage'
import LoginPage from './pages/LoginPage'
import MenuDetailPage from './pages/MenuDetailPage'
import MenusPage from './pages/MenusPage'
import InvitePage from './pages/InvitePage'
import RegisterPage from './pages/RegisterPage'
import RepertoirePage from './pages/RepertoirePage'
import SchedulePage from './pages/SchedulePage'
import ShoppingListDetailPage from './pages/ShoppingListDetailPage'
import ShoppingListsPage from './pages/ShoppingListsPage'

function RootRedirect() {
  const { me, bootstrapDone, mePending } = useAuth()
  if (!bootstrapDone || mePending) {
    return (
      <div className="mx-auto flex min-h-screen max-w-md flex-col justify-center p-8">
        <p className="text-center text-sm text-slate-600">Loading session…</p>
      </div>
    )
  }
  if (me) {
    return <Navigate to="/households" replace />
  }
  return <Navigate to="/login" replace />
}

export function AppRoutes() {
  return (
    <Routes>
      <Route path="/" element={<RootRedirect />} />
      <Route path="/login" element={<LoginPage />} />
      <Route path="/register" element={<RegisterPage />} />
      <Route path="/invite" element={<InvitePage />} />

      <Route element={<RequireAuth />}>
        <Route path="/households" element={<HouseholdsPage />} />
        <Route path="/households/:householdId" element={<HouseholdLayout />}>
          <Route index element={<Navigate to="schedule" replace />} />
          <Route path="schedule" element={<SchedulePage />} />
          <Route path="repertoire" element={<RepertoirePage />} />
          <Route path="repertoire/:dishId" element={<DishDetailPage />} />
          <Route path="menus" element={<MenusPage />} />
          <Route path="menus/:menuId" element={<MenuDetailPage />} />
          <Route path="shopping-lists" element={<ShoppingListsPage />} />
          <Route path="shopping-lists/:listId" element={<ShoppingListDetailPage />} />
        </Route>
      </Route>

      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}
