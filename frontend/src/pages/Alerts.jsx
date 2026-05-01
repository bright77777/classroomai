import React, { useEffect, useState } from 'react'
import { dashboardAlerts } from '../api/metrics'
import LoadingSpinner from '../components/shared/LoadingSpinner'
import AlertBanner from '../components/shared/AlertBanner'
import { useMetricsStore } from '../store/metricsStore'
import { formatDateTime } from '../utils/formatters'

const TYPE_LABELS = {
  FATIGUE_ELEVEE: 'Fatigue élevée',
  DETRESSE_POSSIBLE: 'Détresse possible',
  DISTRACTION_PROLONGEE: 'Distraction prolongée',
  ABSENCE_PROLONGEE: 'Absence prolongée',
  CONFUSION_COLLECTIVE: 'Confusion collective',
}

export default function Alerts() {
  const [items, setItems] = useState([])
  const [loading, setLoading] = useState(true)
  const liveAlerts = useMetricsStore((s) => s.alerts)

  useEffect(() => {
    dashboardAlerts()
      .then(setItems)
      .catch(() => setItems([]))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingSpinner />

  const all = [
    ...liveAlerts.map((a) => ({
      ...a,
      triggered_at: a.triggered_at || new Date().toISOString(),
      message_fr: a.message,
      _live: true,
    })),
    ...items,
  ]

  return (
    <div className="space-y-3">
      <h2 className="text-lg font-semibold text-gray-800 mb-1">Alertes</h2>
      <p className="text-sm text-gray-500 mb-4">
        Les alertes en temps réel apparaissent en haut de la liste.
      </p>
      {all.length === 0 && (
        <div className="card p-6 text-sm text-gray-500 text-center">
          Aucune alerte enregistrée.
        </div>
      )}
      {all.map((a, i) => (
        <div key={a.id || i} className="card p-3">
          <AlertBanner
            severity={a.severity || 'info'}
            message={
              <>
                <span className="font-medium">{TYPE_LABELS[a.alert_type] || a.alert_type}</span>
                {' — '}{a.message_fr || a.message}
                <div className="text-xs text-gray-500 mt-1">
                  {formatDateTime(a.triggered_at)}
                </div>
              </>
            }
          />
        </div>
      ))}
    </div>
  )
}
