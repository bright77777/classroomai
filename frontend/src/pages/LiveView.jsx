import React, { useEffect, useMemo, useState } from 'react'
import { Play, Square } from 'lucide-react'
import { Link, useNavigate } from 'react-router-dom'
import { endSession, listSessions, startSession } from '../api/sessions'
import { listCameras } from '../api/cameras'
import { useSessionWebSocket } from '../hooks/useWebSocket'
import { useMetricsStore } from '../store/metricsStore'
import { useSessionStore } from '../store/sessionStore'
import VideoCanvas from '../components/live/VideoCanvas'
import EngagementGauge from '../components/live/EngagementGauge'
import ClassSummaryBar from '../components/live/ClassSummaryBar'
import StudentBadge from '../components/live/StudentBadge'
import EngagementTimeline from '../components/charts/EngagementTimeline'
import LoadingSpinner from '../components/shared/LoadingSpinner'

export default function LiveView() {
  const navigate = useNavigate()
  const [sessions, setSessions] = useState([])
  const [cameras, setCameras] = useState([])
  const [selectedSubject, setSelectedSubject] = useState('')
  const [selectedCameras, setSelectedCameras] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  const currentSession = useSessionStore((s) => s.currentSession)
  const setSession = useSessionStore((s) => s.setSession)
  const liveStudents = useMetricsStore((s) => s.liveStudents)
  const classSummary = useMetricsStore((s) => s.classSummary)
  const classHistory = useMetricsStore((s) => s.classHistory)

  useSessionWebSocket(currentSession?.id, Boolean(currentSession))

  const reload = async () => {
    setLoading(true)
    try {
      const [s, c] = await Promise.all([listSessions({ status: 'active' }), listCameras()])
      setSessions(s)
      setCameras(c)
      const active = s.find((x) => x.status === 'active')
      if (active) setSession(active)
    } catch (e) {
      setError("Impossible de charger les données")
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { reload() }, [])

  const startNew = async () => {
    if (!selectedSubject || selectedCameras.length === 0) {
      setError('Sélectionnez une matière et au moins une caméra.')
      return
    }
    try {
      const sess = await startSession({
        subject: selectedSubject,
        camera_ids: selectedCameras,
        notes: null,
      })
      setSession(sess)
      reload()
    } catch (e) {
      setError("Échec du démarrage de la séance.")
    }
  }

  const stopCurrent = async () => {
    if (!currentSession) return
    try {
      await endSession(currentSession.id)
      setSession(null)
      reload()
    } catch (e) {
      setError("Échec de l'arrêt.")
    }
  }

  const sortedStudents = useMemo(
    () => [...liveStudents].sort(
      (a, b) => (a.engagement_index ?? 0) - (b.engagement_index ?? 0),
    ),
    [liveStudents],
  )

  const timelineData = useMemo(() => {
    return classHistory.slice(-300).map((p) => ({
      label: new Date(p.ts).toLocaleTimeString('fr-FR'),
      engagement: Number(p.eng?.toFixed(2)) || 0,
      attention: Number(p.att?.toFixed(2)) || 0,
    }))
  }, [classHistory])

  const primaryCameraId = currentSession?.camera_ids?.[0]

  if (loading) return <LoadingSpinner />

  return (
    <div className="grid grid-cols-1 lg:grid-cols-10 gap-6">
      <div className="lg:col-span-7 space-y-4">
        <div className="card p-4 flex flex-wrap items-center gap-3">
          {currentSession ? (
            <>
              <div className="flex-1">
                <div className="text-sm text-gray-500">Séance en cours</div>
                <div className="font-semibold text-gray-800">{currentSession.subject}</div>
              </div>
              <button onClick={stopCurrent} className="btn-danger">
                <Square className="h-4 w-4 mr-2" /> Terminer séance
              </button>
            </>
          ) : (
            <>
              <input
                value={selectedSubject}
                onChange={(e) => setSelectedSubject(e.target.value)}
                placeholder="Matière (ex. Mathématiques)"
                className="input-base flex-1 min-w-40"
              />
              <select
                multiple
                value={selectedCameras}
                onChange={(e) =>
                  setSelectedCameras(
                    Array.from(e.target.selectedOptions).map((o) => o.value)
                  )
                }
                className="input-base flex-1 min-w-40 h-20"
              >
                {cameras.map((c) => (
                  <option key={c.id} value={c.id}>{c.name}</option>
                ))}
              </select>
              <button onClick={startNew} className="btn-primary">
                <Play className="h-4 w-4 mr-2" /> Démarrer séance
              </button>
            </>
          )}
        </div>
        {error && <div className="text-sm text-red-600">{error}</div>}

        {primaryCameraId ? (
          <VideoCanvas
            cameraId={primaryCameraId}
            students={liveStudents}
            onStudentClick={(s) => {
              if (s.student_id) navigate(`/etudiants/${s.student_id}`)
            }}
          />
        ) : (
          <div className="card p-12 text-center text-gray-500">
            Aucune séance active.
          </div>
        )}

        <div className="card p-4">
          <h3 className="text-sm font-semibold text-gray-700 mb-2">
            Engagement classe — 10 dernières minutes
          </h3>
          <EngagementTimeline data={timelineData} />
        </div>
      </div>

      <div className="lg:col-span-3 space-y-4">
        <div className="card p-5 flex flex-col items-center">
          <EngagementGauge value={classSummary?.avg_engagement ?? 0} />
        </div>
        <ClassSummaryBar summary={classSummary} />
        <div className="card p-3">
          <h3 className="text-sm font-semibold text-gray-700 mb-2">Étudiants à risque</h3>
          <div className="space-y-2 max-h-[60vh] overflow-y-auto">
            {sortedStudents.length === 0 && (
              <div className="text-xs text-gray-500">Pas de données.</div>
            )}
            {sortedStudents.map((s) => (
              <StudentBadge
                key={s.student_id || s.anonymous_id || s.track_id}
                student={s}
                onClick={() => s.student_id && navigate(`/etudiants/${s.student_id}`)}
              />
            ))}
          </div>
        </div>
      </div>
    </div>
  )
}
