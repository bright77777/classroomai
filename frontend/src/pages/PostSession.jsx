import React, { useEffect, useState } from 'react'
import { listSessions } from '../api/sessions'
import { sessionMetrics, sessionTimeline } from '../api/metrics'
import EngagementTimeline from '../components/charts/EngagementTimeline'
import ClassHeatmap from '../components/charts/ClassHeatmap'
import LoadingSpinner from '../components/shared/LoadingSpinner'
import ExportButton from '../components/shared/ExportButton'
import { requestSessionCsv, requestSessionPdf } from '../api/reports'
import { formatDateTime, formatScore } from '../utils/formatters'

export default function PostSession() {
  const [sessions, setSessions] = useState([])
  const [selectedId, setSelectedId] = useState('')
  const [timeline, setTimeline] = useState([])
  const [metrics, setMetrics] = useState([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    listSessions({ status: 'completed' })
      .then((data) => {
        setSessions(data)
        if (data[0]) setSelectedId(data[0].id)
      })
      .catch(() => setSessions([]))
  }, [])

  useEffect(() => {
    if (!selectedId) return
    setLoading(true)
    Promise.all([sessionTimeline(selectedId, 60), sessionMetrics(selectedId)])
      .then(([t, m]) => { setTimeline(t); setMetrics(m) })
      .finally(() => setLoading(false))
  }, [selectedId])

  const tlData = timeline.map((p, i) => ({
    label: new Date(p.timestamp).toLocaleTimeString('fr-FR', { hour: '2-digit', minute: '2-digit' }),
    engagement: Number(p.avg_engagement?.toFixed(2)) || 0,
    attention: Number(p.avg_attention?.toFixed(2)) || 0,
    timestamp: p.timestamp,
  }))

  const heatRows = (() => {
    if (!metrics.length) return []
    const groups = new Map()
    const base = new Date(metrics[0].window_start).getTime()
    metrics.forEach((r) => {
      const key = r.student_id || r.anonymous_track_id || 'unknown'
      const minute = Math.floor((new Date(r.window_start).getTime() - base) / 60000)
      if (!groups.has(key)) groups.set(key, { student_label: key.slice(0, 8), cells: [] })
      groups.get(key).cells.push({ minute, engagement: r.engagement_index ?? 0 })
    })
    return Array.from(groups.values())
  })()

  const critical = tlData.filter((t) => t.engagement < 0.3)

  return (
    <div className="space-y-4">
      <div className="card p-4 flex items-center gap-3">
        <label className="text-sm text-gray-600">Séance :</label>
        <select
          value={selectedId}
          onChange={(e) => setSelectedId(e.target.value)}
          className="input-base flex-1"
        >
          <option value="">— Sélectionner —</option>
          {sessions.map((s) => (
            <option key={s.id} value={s.id}>
              {s.subject} — {formatDateTime(s.started_at)}
            </option>
          ))}
        </select>
        {selectedId && (
          <div className="flex gap-2">
            <ExportButton
              label="PDF"
              filename={`rapport_seance_${selectedId}.pdf`}
              onRequest={() => requestSessionPdf(selectedId)}
            />
            <ExportButton
              label="CSV"
              filename={`rapport_seance_${selectedId}.csv`}
              onRequest={() => requestSessionCsv(selectedId)}
            />
          </div>
        )}
      </div>

      {loading && <LoadingSpinner />}

      {!loading && selectedId && (
        <>
          <div className="card p-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-2">Chronologie de la classe</h3>
            <EngagementTimeline data={tlData} />
          </div>
          <div className="card p-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-2">Carte de chaleur — engagement</h3>
            <ClassHeatmap rows={heatRows} />
          </div>
          <div className="card p-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-2">Moments critiques</h3>
            {critical.length === 0 ? (
              <div className="text-sm text-gray-500">Aucune chute prolongée détectée.</div>
            ) : (
              <ul className="text-sm space-y-1">
                {critical.slice(0, 20).map((c, i) => (
                  <li key={i} className="text-gray-700">
                    <span className="font-mono mr-2 text-red-600">{c.label}</span>
                    engagement {formatScore(c.engagement)}
                  </li>
                ))}
              </ul>
            )}
          </div>
        </>
      )}
    </div>
  )
}
