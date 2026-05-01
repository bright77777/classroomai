import React from 'react'
import { LogOut } from 'lucide-react'
import { useNavigate } from 'react-router-dom'
import { useAuthStore } from '../../store/authStore'
import { roleLabel } from '../../utils/formatters'

export default function TopBar() {
  const user = useAuthStore((s) => s.user)
  const clear = useAuthStore((s) => s.clear)
  const navigate = useNavigate()

  if (!user) return null

  const logout = () => {
    clear()
    navigate('/login')
  }

  return (
    <header className="bg-white border-b border-gray-200 px-6 py-3 flex items-center justify-between">
      <div>
        <h1 className="text-base font-semibold text-gray-800">Tableau de bord</h1>
      </div>
      <div className="flex items-center gap-4">
        <div className="text-right">
          <div className="text-sm font-medium text-gray-800">{user.full_name}</div>
          <div className="text-xs text-gray-500">{roleLabel(user.role)}</div>
        </div>
        <button
          onClick={logout}
          className="btn-secondary"
          title="Se déconnecter"
        >
          <LogOut className="h-4 w-4 mr-2" />
          Déconnexion
        </button>
      </div>
    </header>
  )
}
