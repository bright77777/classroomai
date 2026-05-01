import React from 'react'

export default function MetricBadge({ label, value, suffix = '', color = 'text-gray-800' }) {
  return (
    <div className="card p-4">
      <div className="text-xs text-gray-500 uppercase tracking-wide">{label}</div>
      <div className={`mt-2 text-2xl font-semibold ${color}`}>
        {value ?? '—'}{suffix}
      </div>
    </div>
  )
}
