import React, { useState } from 'react'
import { useParams } from 'react-router-dom'
import * as Tabs from '@radix-ui/react-tabs'
import { useStudentProfile } from '../hooks/useStudentProfile'
import LoadingSpinner from '../components/shared/LoadingSpinner'
import RoleGuard from '../components/shared/RoleGuard'
import { ROLES } from '../utils/constants'
import SubjectInterestRadar from '../components/charts/SubjectInterestRadar'
import FatigueEvolutionChart from '../components/charts/FatigueEvolutionChart'
import MetricBadge from '../components/student/MetricBadge'
import ExportButton from '../components/shared/ExportButton'
import { requestOrientationPdf } from '../api/reports'
import { formatDate, formatScore } from '../utils/formatters'

export default function StudentProfile() {
  const { studentId } = useParams()
  const { student, profile, sessions, loading } = useStudentProfile(studentId)
  const [tab, setTab] = useState('historique')

  if (loading || !student) return <LoadingSpinner />

  const fatigueData = sessions.map((s) => ({
    label: new Date(s.started_at).toLocaleDateString('fr-FR'),
    fatigue: s.avg_fatigue || 0,
  }))
  const avgEng = sessions.length ? sessions.reduce((a, b) => a + (b.avg_engagement || 0), 0) / sessions.length : 0
  const avgAtt = sessions.length ? sessions.reduce((a, b) => a + (b.avg_attention || 0), 0) / sessions.length : 0

  return (
    <div>
      <div className="card p-6 mb-4 flex items-center gap-4">
        <div className="h-16 w-16 rounded-full bg-brand/10 text-brand flex items-center justify-center text-xl font-semibold">
          {student.first_name[0]}{student.last_name[0]}
        </div>
        <div className="flex-1">
          <h2 className="text-lg font-semibold text-gray-800">
            {student.first_name} {student.last_name}
          </h2>
          <div className="text-sm text-gray-500">
            {student.student_code} • {student.class_group || 'Aucune classe'} • inscrit le {formatDate(student.created_at)}
          </div>
        </div>
      </div>

      <Tabs.Root value={tab} onValueChange={setTab}>
        <Tabs.List className="flex border-b border-gray-200 mb-4">
          <Tabs.Trigger value="historique" className="px-4 py-2 text-sm font-medium data-[state=active]:text-brand data-[state=active]:border-b-2 data-[state=active]:border-brand text-gray-600">
            Historique
          </Tabs.Trigger>
          <RoleGuard allow={[ROLES.CONSEILLER, ROLES.ADMIN]}>
            <Tabs.Trigger value="orientation" className="px-4 py-2 text-sm font-medium data-[state=active]:text-brand data-[state=active]:border-b-2 data-[state=active]:border-brand text-gray-600">
              Orientation
            </Tabs.Trigger>
          </RoleGuard>
        </Tabs.List>

        <Tabs.Content value="historique" className="space-y-4">
          <div className="grid grid-cols-3 gap-4">
            <MetricBadge label="Engagement moyen" value={formatScore(avgEng)} />
            <MetricBadge label="Attention moyenne" value={formatScore(avgAtt)} />
            <MetricBadge label="Séances suivies" value={sessions.length} />
          </div>
          <div className="card p-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-2">Évolution de la fatigue</h3>
            <FatigueEvolutionChart data={fatigueData} />
          </div>
          <div className="card p-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-2">Intérêt par matière</h3>
            <SubjectInterestRadar profiles={profile} />
          </div>
          <div className="card p-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-2">Séances récentes</h3>
            <table className="w-full text-sm">
              <thead className="text-xs text-gray-500 uppercase">
                <tr>
                  <th className="text-left py-2">Date</th>
                  <th className="text-left py-2">Matière</th>
                  <th className="text-right py-2">Engagement</th>
                  <th className="text-right py-2">Attention</th>
                  <th className="text-left py-2">Émotion</th>
                </tr>
              </thead>
              <tbody>
                {sessions.map((s) => (
                  <tr key={s.session_id} className="border-t border-gray-100">
                    <td className="py-2 text-gray-700">{formatDate(s.started_at)}</td>
                    <td className="py-2 text-gray-700">{s.subject}</td>
                    <td className="py-2 text-right">{formatScore(s.avg_engagement)}</td>
                    <td className="py-2 text-right">{formatScore(s.avg_attention)}</td>
                    <td className="py-2 text-gray-700">{s.dominant_emotion || '—'}</td>
                  </tr>
                ))}
                {!sessions.length && (
                  <tr><td colSpan={5} className="py-4 text-center text-xs text-gray-500">Aucune séance enregistrée.</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </Tabs.Content>

        <Tabs.Content value="orientation" className="space-y-4">
          <div className="card p-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-2">Top 3 matières</h3>
            <ol className="list-decimal pl-5 text-sm text-gray-700">
              {profile.slice(0, 3).map((p) => (
                <li key={p.id}>{p.subject} — score {formatScore(p.interest_score, 1)}</li>
              ))}
              {!profile.length && <li className="list-none text-xs text-gray-500">Pas encore de données suffisantes.</li>}
            </ol>
          </div>
          <div className="card p-4">
            <h3 className="text-sm font-semibold text-gray-700 mb-2">Bottom 3 matières</h3>
            <ol className="list-decimal pl-5 text-sm text-gray-700">
              {profile.slice(-3).reverse().map((p) => (
                <li key={p.id}>{p.subject} — score {formatScore(p.interest_score, 1)}</li>
              ))}
            </ol>
          </div>
          <div className="card p-4">
            <ExportButton
              label="Télécharger rapport PDF"
              filename={`rapport_orientation_${student.id}.pdf`}
              onRequest={() => requestOrientationPdf(student.id)}
            />
          </div>
        </Tabs.Content>
      </Tabs.Root>
    </div>
  )
}
