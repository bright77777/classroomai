import { useEffect, useState } from 'react'
import { listSessions } from '../api/sessions'

export const useActiveSessions = () => {
  const [sessions, setSessions] = useState([])
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState(null)

  useEffect(() => {
    let alive = true
    setLoading(true)
    listSessions({ status: 'active' })
      .then((data) => {
        if (alive) setSessions(data)
      })
      .catch((e) => alive && setError(e))
      .finally(() => alive && setLoading(false))
    return () => {
      alive = false
    }
  }, [])

  return { sessions, loading, error }
}
