import React from 'react'
import { engagementColor } from '../../utils/colors'

export default function EngagementGauge({ value = 0, label = 'Engagement classe' }) {
  // value is 0..1 (or -1..1 — clamp to 0..100 visually)
  const pct = Math.max(0, Math.min(100, Math.round(((value + 1) / 2) * 100)))
  const color = engagementColor(value)
  return (
    <div className="flex flex-col items-center">
      <div className="relative h-32 w-32">
        <svg viewBox="0 0 36 36" className="h-32 w-32 -rotate-90">
          <circle cx="18" cy="18" r="16" fill="none" stroke="#e5e7eb" strokeWidth="3" />
          <circle
            cx="18" cy="18" r="16" fill="none"
            stroke={color} strokeWidth="3" strokeLinecap="round"
            strokeDasharray={`${pct} ${100 - pct}`}
          />
        </svg>
        <div className="absolute inset-0 flex flex-col items-center justify-center">
          <span className="text-2xl font-bold text-gray-800">{pct}%</span>
        </div>
      </div>
      <div className="mt-2 text-xs text-gray-500">{label}</div>
    </div>
  )
}
