import React from 'react'
import { Cell, Pie, PieChart, ResponsiveContainer, Tooltip } from 'recharts'
import { emotionLabel } from '../../utils/formatters'

const COLORS = {
  happy: '#10b981',
  sad: '#3b82f6',
  angry: '#ef4444',
  neutral: '#6b7280',
  surprise: '#f59e0b',
  fear: '#8b5cf6',
  disgust: '#84cc16',
  confusion: '#ec4899',
}

export default function EmotionDistribution({ emotions = {}, height = 240 }) {
  const data = Object.entries(emotions)
    .filter(([, v]) => v != null && v > 0)
    .map(([k, v]) => ({ name: emotionLabel(k), key: k, value: Number(v) }))
  if (!data.length) {
    return <div className="text-center text-sm text-gray-500 py-8">Aucune donnée d'émotion</div>
  }
  return (
    <ResponsiveContainer width="100%" height={height}>
      <PieChart>
        <Pie data={data} dataKey="value" nameKey="name" innerRadius={50} outerRadius={90}>
          {data.map((entry) => (
            <Cell key={entry.key} fill={COLORS[entry.key] || '#9ca3af'} />
          ))}
        </Pie>
        <Tooltip formatter={(v) => `${(Number(v) * 100).toFixed(1)} %`} />
      </PieChart>
    </ResponsiveContainer>
  )
}
