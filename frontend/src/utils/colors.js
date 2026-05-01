export const engagementColor = (value) => {
  if (value == null || Number.isNaN(value)) return '#9ca3af'
  if (value > 0.5) return '#10b981'
  if (value > 0.1) return '#f59e0b'
  return '#ef4444'
}

export const engagementBadge = (value) => {
  if (value == null || Number.isNaN(value)) return 'bg-gray-100 text-gray-700'
  if (value > 0.5) return 'bg-green-100 text-green-800'
  if (value > 0.1) return 'bg-orange-100 text-orange-800'
  return 'bg-red-100 text-red-800'
}

export const fatigueColor = (value) => {
  if (value == null) return '#9ca3af'
  if (value < 0.4) return '#10b981'
  if (value < 0.75) return '#f59e0b'
  return '#ef4444'
}
