import { useEffect, useState } from 'react'
import { getStudent } from '../api/students'
import { studentProfile, studentSessions } from '../api/metrics'

export const useStudentProfile = (studentId) => {
  const [data, setData] = useState({ student: null, profile: [], sessions: [] })
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState(null)

  useEffect(() => {
    if (!studentId) return
    let alive = true
    setLoading(true)
    Promise.all([
      getStudent(studentId),
      studentProfile(studentId),
      studentSessions(studentId),
    ])
      .then(([student, profile, sessions]) => {
        if (alive) setData({ student, profile, sessions })
      })
      .catch((e) => alive && setError(e))
      .finally(() => alive && setLoading(false))
    return () => { alive = false }
  }, [studentId])

  return { ...data, loading, error }
}
