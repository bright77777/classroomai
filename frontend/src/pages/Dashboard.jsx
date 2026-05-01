import React, { useEffect, useState } from 'react'
import { Activity, Camera, Users, Bell } from 'lucide-react'
import { dashboardOverview } from '../api/metrics'
import LoadingSpinner from '../components/shared/LoadingSpinner'

const Stat = ({ icon: Icon, label, value, color = 'text-brand' }) => (
  <div className="card p-5 flex items-center gap-4">
    <div className={`h-10 w-10 rounded-md bg-brand/10 flex items-center justify-center ${color}`}>
      <Icon className="h-5 w-5" />
    </div>
    <div>
      <div className="text-xs text-gray-500 uppercase">{label}</div>
      <div className="text-2xl font-semibold text-gray-800">{value ?? '—'}</div>
    </div>
  </div>
)

export default function Dashboard() {
  const [overview, setOverview] = useState(null)
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    dashboardOverview()
      .then(setOverview)
      .catch(() => setOverview(null))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingSpinner />
  return (
    <div>
      <h2 className="text-xl font-semibold text-gray-800 mb-4">Vue d'ensemble</h2>
      <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
        <Stat icon={Activity} label="Séances actives" value={overview?.active_sessions} />
        <Stat icon={Camera} label="Caméras en ligne" value={`${overview?.cameras_online ?? 0} / ${overview?.cameras_total ?? 0}`} />
        <Stat icon={Users} label="Étudiants enrôlés" value={overview?.students_enrolled} />
        <Stat icon={Bell} label="Alertes récentes" value="—" />
      </div>
      <div className="mt-8 text-sm text-gray-500">
        Sélectionnez une vue dans la barre latérale pour démarrer.
      </div>
    </div>
  )
}
