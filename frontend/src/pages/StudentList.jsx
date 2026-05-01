import React, { useEffect, useState } from 'react'
import { listStudents } from '../api/students'
import LoadingSpinner from '../components/shared/LoadingSpinner'
import StudentCard from '../components/student/StudentCard'

export default function StudentList() {
  const [students, setStudents] = useState([])
  const [loading, setLoading] = useState(true)
  const [filter, setFilter] = useState('')

  useEffect(() => {
    listStudents()
      .then(setStudents)
      .catch(() => setStudents([]))
      .finally(() => setLoading(false))
  }, [])

  if (loading) return <LoadingSpinner />

  const filtered = students.filter((s) => {
    if (!filter) return true
    const q = filter.toLowerCase()
    return (
      s.first_name.toLowerCase().includes(q)
      || s.last_name.toLowerCase().includes(q)
      || s.student_code.toLowerCase().includes(q)
      || (s.class_group || '').toLowerCase().includes(q)
    )
  })

  return (
    <div className="space-y-4">
      <div className="card p-4">
        <input
          className="input-base"
          placeholder="Rechercher un étudiant…"
          value={filter}
          onChange={(e) => setFilter(e.target.value)}
        />
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
        {filtered.map((s) => <StudentCard key={s.id} student={s} />)}
        {!filtered.length && (
          <div className="text-sm text-gray-500 col-span-full text-center py-6">
            Aucun étudiant.
          </div>
        )}
      </div>
    </div>
  )
}
