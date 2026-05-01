import React, { useEffect, useState } from 'react'
import { Bar, BarChart, CartesianGrid, ResponsiveContainer, Tooltip, XAxis, YAxis, Line, LineChart } from 'recharts'
import { listStudents } from '../api/students'
import { orientationReport } from '../api/metrics'
import { requestOrientationPdf } from '../api/reports'
import LoadingSpinner from '../components/shared/LoadingSpinner'
import SubjectInterestRadar from '../components/charts/SubjectInterestRadar'
import ExportButton from '../components/shared/ExportButton'
import { formatScore } from '../utils/formatters'

export default function OrientationReport() {
  const [students, setStudents] = useState([])
  const [selectedId, setSelectedId] = useState('')
  const [report, setReport] = useState(null)
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    listStudents().then(setStudents).catch(() => setStudents([]))
  }, [])

  useEffect(() => {
    if (!selectedId) { setReport(null); return }
    setLoading(true)
    orientationReport(selectedId)
      .then(setReport)
      .catch(() => setReport(null))
      .finally(() => setLoading(false))
  }, [selectedId])

  const profiles = report?.subject_profiles || []
  const barData = profiles.map((p) => ({ subject: p.subject, score: Number((p.interest_score || 0).toFixed(1)) }))

  const trends = report?.trends || {}
  const trendData = Object.entries(trends).flatMap(([subject, items]) =>
    items.map((it) => ({
      subject,
      label: new Date(it.started_at).toLocaleDateString('fr-FR'),
      engagement: Number((it.avg_engagement || 0).toFixed(2)),
    }))
  )

  return (
    <div className="space-y-4">
      <div className="card p-4 flex items-center gap-3">
        <label className="text-sm text-gray-600">Étudiant :</label>
        <select
          value={selectedId}
          onChange={(e) => setSelectedId(e.target.value)}
          className="input-base flex-1"
        >
          <option value="">— Sélectionner —</option>
          {students.map((s) => (
            <option key={s.id} value={s.id}>
              {s.last_name} {s.first_name} ({s.student_code})
            </option>
          ))}
        </select>
        {selectedId && (
          <ExportButton
            label="Télécharger PDF"
            filename={`rapport_orientation_${selectedId}.pdf`}
            onRequest={() => requestOrientationPdf(selectedId)}
          />
        )}
      </div>

      {loading && <LoadingSpinner />}

      {!loading && report && (
        <>
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div className="card p-4">
              <h3 className="text-sm font-semibold text-gray-700 mb-2">Radar d'intérêt</h3>
              <SubjectInterestRadar profiles={profiles} />
            </div>
            <div className="card p-4">
              <h3 className="text-sm font-semibold text-gray-700 mb-2">Classement par matière</h3>
              <ResponsiveContainer width="100%" height={280}>
                <BarChart data={barData} layout="vertical">
                  <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                  <XAxis type="number" domain={[0, 100]} tick={{ fontSize: 11 }} />
                  <YAxis type="category" dataKey="subject" tick={{ fontSize: 11 }} width={120} />
                  <Tooltip />
                  <Bar dataKey="score" fill="#2563eb" />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </div>

          <div className="card p-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-2">Évolution mensuelle de l'engagement</h3>
            <ResponsiveContainer width="100%" height={280}>
              <LineChart data={trendData}>
                <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
                <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                <YAxis domain={[-1, 1]} tick={{ fontSize: 11 }} />
                <Tooltip />
                <Line type="monotone" dataKey="engagement" stroke="#10b981" strokeWidth={2} />
              </LineChart>
            </ResponsiveContainer>
          </div>

          <div className="card p-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-2">Recommandations automatiques</h3>
            <p className="text-sm text-gray-700 leading-relaxed">{report.narrative_fr}</p>
          </div>
        </>
      )}
    </div>
  )
}
