import React from 'react'
import { useAuthStore } from '../../store/authStore'

export default function RoleGuard({ allow = [], children, fallback = null }) {
  const user = useAuthStore((s) => s.user)
  if (!user) return null
  if (!allow.includes(user.role)) return fallback
  return <>{children}</>
}
