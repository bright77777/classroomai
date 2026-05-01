import React from 'react'
import { useAuthStore } from '../store/authStore'
import { roleLabel } from '../utils/formatters'

export default function Administration() {
  const user = useAuthStore((s) => s.user)
  return (
    <div className="space-y-4">
      <div className="card p-6">
        <h2 className="text-lg font-semibold text-gray-800 mb-2">Administration</h2>
        <p className="text-sm text-gray-600">
          Connecté en tant que <b>{user?.full_name}</b> ({roleLabel(user?.role)}).
        </p>
        <p className="text-sm text-gray-600 mt-3">
          La gestion fine des utilisateurs (création, désactivation, changement de rôle)
          peut être effectuée directement en base de données via le script <code>scripts/seed_admin.py</code>
          ou par intégration future avec un annuaire d'établissement.
        </p>
      </div>
      <div className="card p-6">
        <h3 className="text-sm font-semibold text-gray-700 mb-2">Configuration</h3>
        <ul className="text-sm text-gray-600 list-disc pl-5 space-y-1">
          <li>Variables d'environnement : voir <code>backend/.env</code></li>
          <li>Migrations base de données : <code>make migrate</code></li>
          <li>Workers Celery : <code>make worker</code> + <code>make beat</code></li>
        </ul>
      </div>
    </div>
  )
}
