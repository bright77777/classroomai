import React from 'react'
import { engagementBadge } from '../../utils/colors'
import { formatScore } from '../../utils/formatters'

export default function StudentBadge({ student, onClick }) {
  const eng = student.engagement_index
  const klass = engagementBadge(eng)
  const name = student.display_name || (student.student_id ? `Étudiant ${String(student.student_id).slice(0,8)}` : student.anonymous_id || 'Anonyme')
  return (
    <button
      onClick={onClick}
      className="w-full text-left px-3 py-2 rounded-md border border-gray-200 hover:bg-gray-50 transition flex items-center justify-between"
    >
      <div>
        <div className="text-sm font-medium text-gray-800">{name}</div>
        <div className="text-xs text-gray-500">
          Att {formatScore(student.attention_score)} • Fat {formatScore(student.fatigue_estimate)}
        </div>
      </div>
      <span className={`badge ${klass}`}>{formatScore(eng)}</span>
    </button>
  )
}
