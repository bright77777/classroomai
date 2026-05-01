import React from 'react'
import { NavLink } from 'react-router-dom'
import {
  Activity, Bell, Camera, GraduationCap, LayoutDashboard, ShieldCheck, UserPlus, Users, Compass,
} from 'lucide-react'
import { useAuthStore } from '../../store/authStore'
import { ROLES } from '../../utils/constants'

const NAV_ITEMS = [
  { to: '/live', label: 'Vue en direct', icon: Activity, roles: [ROLES.ENSEIGNANT, ROLES.ADMIN] },
  { to: '/etudiants', label: 'Profil étudiant', icon: GraduationCap, roles: [ROLES.ENSEIGNANT, ROLES.ADMIN, ROLES.CONSEILLER, ROLES.PSYCHOLOGUE] },
  { to: '/analyse', label: 'Analyse post-séance', icon: LayoutDashboard, roles: [ROLES.ENSEIGNANT, ROLES.ADMIN] },
  { to: '/orientation', label: "Rapport d'orientation", icon: Compass, roles: [ROLES.CONSEILLER, ROLES.ADMIN] },
  { to: '/alertes', label: 'Alertes', icon: Bell, roles: [ROLES.PSYCHOLOGUE, ROLES.ADMIN] },
  { to: '/cameras', label: 'Caméras', icon: Camera, roles: [ROLES.ADMIN] },
  { to: '/etudiants/gestion', label: 'Étudiants', icon: UserPlus, roles: [ROLES.ADMIN, ROLES.ENSEIGNANT] },
  { to: '/admin', label: 'Administration', icon: ShieldCheck, roles: [ROLES.ADMIN] },
]

export default function Sidebar() {
  const user = useAuthStore((s) => s.user)
  if (!user) return null
  const items = NAV_ITEMS.filter((i) => i.roles.includes(user.role))

  return (
    <aside className="hidden md:flex md:w-64 flex-col bg-slate-900 text-slate-100">
      <div className="px-6 py-6 border-b border-slate-800">
        <div className="flex items-center gap-2">
          <Users className="h-7 w-7 text-brand" />
          <span className="text-lg font-semibold">ClassroomAI</span>
        </div>
        <p className="text-xs text-slate-400 mt-1">Analyse comportementale</p>
      </div>
      <nav className="flex-1 px-3 py-4 space-y-1">
        {items.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            className={({ isActive }) =>
              `flex items-center gap-3 px-3 py-2 rounded-md text-sm transition ${
                isActive
                  ? 'bg-slate-800 text-white'
                  : 'text-slate-300 hover:bg-slate-800 hover:text-white'
              }`
            }
          >
            <Icon className="h-4 w-4" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>
      <div className="px-6 py-4 border-t border-slate-800 text-xs text-slate-500">
        Version 1.0.0
      </div>
    </aside>
  )
}
