import React from 'react'
import { formatScore } from '../../utils/formatters'

export default function ComparisonWidget({ studentValue, classValue, label }) {
  const diff = (Number(studentValue || 0) - Number(classValue || 0)).toFixed(2)
  const positive = Number(diff) >= 0
  return (
    <div className="card p-4">
      <div className="text-xs text-gray-500">{label}</div>
      <div className="flex items-end gap-3 mt-1">
        <span className="text-xl font-semibold text-gray-800">{formatScore(studentValue)}</span>
        <span className="text-xs text-gray-500">vs classe {formatScore(classValue)}</span>
      </div>
      <div className={`text-xs mt-1 ${positive ? 'text-green-600' : 'text-red-600'}`}>
        {positive ? '+' : ''}{diff}
      </div>
    </div>
  )
}
