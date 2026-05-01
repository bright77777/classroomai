import React from 'react'
import { GraduationCap } from 'lucide-react'
import { Link } from 'react-router-dom'

export default function StudentCard({ student }) {
  return (
    <Link
      to={`/etudiants/${student.id}`}
      className="card p-4 flex items-center gap-3 hover:shadow-md transition"
    >
      <div className="h-10 w-10 rounded-full bg-brand/10 text-brand flex items-center justify-center">
        <GraduationCap className="h-5 w-5" />
      </div>
      <div className="flex-1">
        <div className="text-sm font-medium text-gray-800">
          {student.first_name} {student.last_name}
        </div>
        <div className="text-xs text-gray-500">
          {student.student_code} • {student.class_group || 'Aucune classe'}
        </div>
      </div>
      <span className={`badge ${student.has_embedding ? 'bg-green-100 text-green-700' : 'bg-gray-100 text-gray-600'}`}>
        {student.has_embedding ? 'Enrôlé' : 'À enrôler'}
      </span>
    </Link>
  )
}
