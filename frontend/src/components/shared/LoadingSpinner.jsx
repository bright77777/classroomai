import React from 'react'

export default function LoadingSpinner({ label = 'Chargement…', className = '' }) {
  return (
    <div className={`flex items-center gap-3 text-gray-500 text-sm ${className}`}>
      <div className="h-4 w-4 rounded-full border-2 border-brand border-t-transparent animate-spin" />
      <span>{label}</span>
    </div>
  )
}
